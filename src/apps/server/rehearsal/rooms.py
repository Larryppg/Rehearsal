"""Serialize room commands and persist every accepted batch before publishing."""
from collections.abc import Callable
from copy import deepcopy
import os
from threading import RLock
from time import monotonic_ns
from uuid import uuid4

from rehearsal_core import (
    PENDING, Principal, Transition, advance, apply_event, authorize, check_revision, initialize, manual,
    record_result, require,
)
from rehearsal_eta import Estimator
from rehearsal_perception import Perception
from rehearsal_schedule import options_for, search
from src.packages.contracts import ContractError, DOC, validate

from .proposals import available_segments, build_proposal, handle_proposal, publish_proposal
from .quick_rehearsal import prepare_quick_rehearsal
from .storage import Repository, encode


class Rooms:
    def __init__(self, repo: Repository, *, clock_ms: Callable[[], int] | None = None):
        self.repo = repo
        self.lock = RLock()
        self.now = clock_ms or (lambda: monotonic_ns() // 1_000_000)
        self.anchors: dict[str, int] = {}
        self.publish: Callable[[list[DOC], DOC], None] = lambda events, state: None
        self.notify: Callable[[str, str], None] = lambda room, text: None
        self.perception: dict[str, Perception] = {}
        self.tempo: dict[str, Estimator] = {}
        self.final_ids: dict[str, set[str]] = {}
        self.max_sessions = max(1, int(os.getenv("MAX_SESSIONS", "4")))

    def snapshot(self, room_id: str, at: int | None = None) -> DOC:
        with self.lock:
            state = self.repo.snapshot(room_id)
            require(state is not None, "NOT_FOUND", "会话不存在")
            at = self.now() if at is None else at
            return advance(state, at - self.anchors.get(room_id, at))

    def create(self, plan: DOC, data: DOC, actor: Principal) -> DOC:
        with self.lock, self.repo.write():
            self.check_capacity()
            event = initialize(uuid4().hex, plan, data["mode"], data["source"], actor.actor_id)
            state = apply_event(None, event)
            self.repo.write_room(state, [event], new=True)
        return state

    def check_capacity(self) -> None:
        count = self.repo.db.execute(
            "SELECT COUNT(*) FROM sessions WHERE phase IN ('READY','RUNNING','PAUSED')",
        ).fetchone()[0]
        require(count < self.max_sessions, "RATE_LIMIT", "活跃会话已达上限，请结束不使用的会话")

    def create_quick(self, script: str, room: str, actor: Principal) -> DOC:
        require(actor.role == "HOST", "FORBIDDEN", "该角色没有操作权限")
        command_id = f"quick-{room}"
        with self.lock:
            with self.repo.write():
                existing = self.repo.snapshot(room)
                if existing is not None:
                    previous = self.repo.previous_command(room, command_id)
                    require(previous is not None, "DUPLICATE_CONFLICT", "此试讲编号已被使用")
                    plan = self.repo.plan(existing["plan_rev"])
                    original = plan["segments"][0]["variants"][0]["blocks"][0]["text"]
                    require(original == script, "DUPLICATE_CONFLICT", "此试讲编号已用于另一段讲稿")
                    return self.snapshot(room)

                self.check_capacity()
                project, plan = prepare_quick_rehearsal(script, actor)
                created = initialize(room, plan, "REHEARSAL", "REAL", actor.actor_id)
                state = apply_event(None, created)
                segment = plan["segments"][0]
                command = validate("Command", {
                    "command_id": command_id, "session_id": room, "actor_id": actor.actor_id,
                    "expected_state_rev": state["state_rev"], "action": "session.start",
                    "payload": {"speaker_id": segment["speaker_id"], "segment_id": segment["id"]},
                })
                transition = Transition(state, actor.actor_id)
                authorize(command, state, actor)
                check_revision(command, state)
                self.apply_command(transition, plan, command, actor)
                transition.events.insert(0, created)
                self.repo.insert_project(project)
                self.repo.insert_plan(plan)
                self.repo.write_room(transition.state, transition.events, new=True)
                self.repo.add_command(command, record_result(command, transition.state, None, True))
            self.publish_committed(transition, self.now())
            return transition.state

    def publish_committed(self, transition: Transition, at: int) -> None:
        state = transition.state
        if state["phase"] == "RUNNING":
            self.anchors[state["session_id"]] = at
        else:
            self.anchors.pop(state["session_id"], None)
        if transition.events:
            room = state["session_id"]
            listener = self.perception.get(room)
            tracker = self.tempo.get(room)
            for event in transition.events:
                kind = event["type"]
                if listener and (kind in {"session.phase", "audio.gap", "audio.consent_changed"}
                                 or kind == "tracking.changed" and event["actor_id"] is not None):
                    listener.reset()
                if kind in {"speaker.changed", "cursor.changed"} and event["actor_id"] is not None:
                    listener = self.perception.setdefault(room, Perception())
                    listener.reset()
                    listener.lock_until = state["elapsed_ms"] + 5000
                if tracker and (kind == "audio.gap" or kind == "audio.consent_changed"):
                    tracker.reset()
            if state["phase"] in {"ENDED", "ABORTED"}:
                self.perception.pop(room, None)
                self.tempo.pop(room, None)
                self.final_ids.pop(room, None)
            self.publish(transition.events, state)

    def command(self, command: DOC, actor: Principal) -> DOC:
        validate("Command", command)
        room = command["session_id"]
        with self.lock:
            at = self.now()
            state = self.snapshot(room, at)
            try:
                authorize(command, state, actor)
            except ContractError as exc:
                return record_result(command, state, exc, False)

            previous = self.repo.previous_command(room, command["command_id"])
            if previous is not None:
                request, result = previous
                if request == encode(command):
                    return result
                return record_result(command, state, ContractError(
                    "DUPLICATE_CONFLICT", "此命令编号已用于另一项操作",
                ), False)

            transition = Transition(state, actor.actor_id)
            transition.expire_proposal()
            error = None
            try:
                check_revision(command, transition.state)
                plan = self.repo.plan(state["plan_rev"])
                draft = Transition(transition.state, actor.actor_id)
                self.apply_command(draft, plan, command, actor)
                transition.state = draft.state
                transition.events.extend(draft.events)
            except ContractError as exc:
                error = exc
            result = record_result(command, transition.state, error, bool(transition.events))
            with self.repo.write():
                self.repo.write_room(transition.state, transition.events)
                self.repo.add_command(command, result)
            self.publish_committed(transition, at)
            return result

    def apply_command(self, transition: Transition, plan: DOC, command: DOC, actor: Principal):
        action = command["action"]
        if action.startswith("proposal."):
            handle_proposal(transition, plan, action, command["payload"], actor, self.verify_auto)
        elif action == "schedule.request":
            self.propose(transition, plan, actor)
        else:
            manual(transition, plan, command, actor)

    def verify_auto(self, plan: DOC, state: DOC, proposal: DOC) -> None:
        tracker = self.tempo.get(state["session_id"])
        require(tracker is not None and self.healthy_for_schedule(state),
                "INVALID_STATE", "语音状态已经变化，请重新计算")
        rows = self.cost_rows(plan, state, tracker)
        costs = dict.fromkeys(state["budget_ms"], 0)
        for row in rows:
            allowed = [option for option in row if option.variant == proposal["selected_variants"][option.segment]]
            require(bool(allowed), "CONSTRAINT_VIOLATION", "选中的分支已经不可用")
            fastest = min(allowed, key=lambda option: option.milliseconds)
            costs[fastest.member] += fastest.milliseconds
        require(all(state["used_ms"][key] + costs[key] <= proposal["budget_ms"][key] for key in costs),
                "CONSTRAINT_VIOLATION", "当前语速或剩余预算已变化，请重新计算")

    @staticmethod
    def healthy_for_schedule(state: DOC) -> bool:
        return (state["phase"] == "RUNNING" and state["asr_state"] == "STREAMING"
                and state["track_state"] not in {"UNCERTAIN", "OFF_SCRIPT"}
                and state["identity_state"] == "ACTIVE")

    def cost_rows(self, plan: DOC, state: DOC, tracker: Estimator):
        def rate(member):
            pace, _, _, _, pause = tracker.pace(member, state["elapsed_ms"], healthy=True)
            return pace, pause
        return options_for(plan, state, available_segments(plan, state), rate)

    def propose(self, transition: Transition, plan: DOC, actor: Principal) -> None:
        state = transition.state
        room = state["session_id"]
        tracker = self.tempo.get(room)
        require(tracker is not None and self.healthy_for_schedule(state), "INVALID_STATE", "当前缺少有效的语音和跟稿状态")
        estimates = tracker.evaluate(plan, state, available_segments(plan, state))
        require(estimates[-1]["confidence"] != "LOW", "INVALID_STATE", "当前语音样本不足，稍后可重试")
        rows = self.cost_rows(plan, state, tracker)
        result = search(
            rows, total_ms=plan["total_ms"], elapsed_ms=state["elapsed_ms"],
            used=state["used_ms"], minimum={m["id"]: m["min_ms"] for m in plan["members"]},
            target={m["id"]: m["target_ms"] for m in plan["members"]},
            baseline=state["selected_variants"], required={c["id"] for c in plan["claims"] if c["mandatory"]},
            covered={key for key, value in state["coverage"].items() if value["status"] == "COVERED"},
            prerequisites={c["id"]: tuple(c["requires"]) for c in plan["claims"]},
            compare_budget=state["budget_ms"],
        )
        if result.candidate is None:
            hint = "预计超时，当前没有满足必讲与预算的方案" if result.complete else "调度搜索达到时间上限，尚未确认可行方案"
            if result.min_required_ms is not None:
                hint += f"。最短估计仍需 {(result.min_required_ms + 999) // 1000} 秒"
            self.notify(room, hint)
            return
        candidate = result.candidate
        selected = {**state["selected_variants"], **{option.segment: option.variant for option in candidate.options}}
        faster = round(100 * max((option.acceleration - 1 for option in candidate.options), default=0))
        text = "基于当前语速重算未来讲稿与预算"
        if faster:
            text += f"，部分段落建议在舒适语速内提速不超过 {faster}%"
        if not result.complete:
            text += "。已找到限时可行解"
        if selected == state["selected_variants"] and candidate.budget == state["budget_ms"]:
            self.notify(room, text if faster else "当前安排已可覆盖剩余讲稿")
            return
        proposal = build_proposal(state, plan, actor, selected, candidate.budget, candidate.reserve, text,
                                  kind="AUTO", remaining=candidate.duration,
                                  savings=max(0, estimates[-1]["remaining_ms"] - candidate.duration),
                                  search_complete=result.complete)
        publish_proposal(transition, proposal)

    def observe(self, room: str, apply: Callable[[Transition], None]) -> None:
        with self.lock:
            at = self.now()
            change = Transition(self.snapshot(room, at))
            apply(change)
            if change.events:
                with self.repo.write():
                    self.repo.write_room(change.state, change.events)
                self.publish_committed(change, at)

    def speech(self, room: str, chunk: DOC) -> None:
        with self.lock:
            at = self.now()
            state = self.snapshot(room, at)
            if state["phase"] != "RUNNING" or not state["audio_consent"] or chunk["kind"] != "final":
                return
            accepted = self.final_ids.setdefault(room, set())
            if chunk["chunk_id"] in accepted:
                return
            plan = self.repo.plan(state["plan_rev"])
            change = Transition(state)
            perception = deepcopy(self.perception[room]) if room in self.perception else Perception()
            tempo = deepcopy(self.tempo[room]) if room in self.tempo else Estimator()
            perception.observe(change, plan, chunk)
            event = next(event for event in change.events if event["type"] == "speech.final")
            speaker = event["payload"]["confirmed_speaker"]
            if speaker:
                member = next(member for member in plan["members"] if member["id"] == speaker)
                tempo.ingest(member, chunk)
            with self.repo.write():
                self.repo.write_room(change.state, change.events)
            self.perception[room] = perception
            self.tempo[room] = tempo
            accepted.add(chunk["chunk_id"])
            self.publish_committed(change, at)

    def checkpoint(self) -> None:
        with self.lock:
            at = self.now()
            for stored in self.repo.running():
                state = self.snapshot(stored["session_id"], at)
                transition = Transition(state)
                transition.expire_proposal()
                room = state["session_id"]
                listener = self.perception.get(room)
                timed_out = listener and listener.handoff_ms is not None and state["elapsed_ms"] - listener.handoff_ms >= 10000
                if timed_out:
                    transition.emit("identity.changed", identity_state="UNKNOWN", candidate_id=None,
                                    reason="交接信号已超时，请确认发言人")
                tracker = self.tempo.setdefault(room, Estimator())
                if state["elapsed_ms"] - tracker.last_evaluation >= 2000:
                    plan = self.repo.plan(state["plan_rev"])
                    tracker.last_evaluation = state["elapsed_ms"]
                    estimates = tracker.evaluate(plan, transition.state, available_segments(plan, transition.state))
                    transition.emit("eta.updated", estimates=estimates)
                    risk = tracker.check_risk(estimates[-1], state["elapsed_ms"])
                    if risk == "clear":
                        self.notify(room, "")
                    elif risk == "warn":
                        self.notify(room, "预计剩余讲稿可能超过团队预算")
                        pending = transition.state["proposal"]
                        if not pending or pending["status"] not in PENDING:
                            try:
                                self.propose(transition, plan, Principal("host", "HOST"))
                            except ContractError:
                                pass
                with self.repo.write():
                    self.repo.write_room(transition.state, transition.events)
                if timed_out:
                    listener.reset()
                self.publish_committed(transition, at)

    def recover(self) -> None:
        with self.lock:
            for state in self.repo.running():
                transition = Transition(state)
                transition.emit("session.recovered", phase="PAUSED", reason="服务重启，已回到最后检查点")
                at = state["elapsed_ms"]
                transition.emit("audio.gap", source_id="server", epoch=0, start_ms=at, end_ms=at,
                                reason="检查点到重启期间没有可用时钟或音频")
                with self.repo.write():
                    self.repo.write_room(transition.state, transition.events)
