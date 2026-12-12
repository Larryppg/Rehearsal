"""Authoritative session transitions and deterministic event replay."""
from copy import deepcopy
from dataclasses import dataclass
from typing import Iterable
from uuid import uuid4

from src.packages.contracts import ContractError, DOC, VERSION, validate

STRUCTURAL = frozenset({
    "session.phase", "speaker.changed", "cursor.changed", "coverage.changed",
    "slide.changed", "schedule.applied", "session.recovered", "audio.consent_changed",
})
PENDING = frozenset({"PENDING", "PARTIALLY_ACKED"})
TERMINAL = frozenset({"ENDED", "ABORTED"})
MEMBER_ACTIONS = frozenset({"proposal.approve", "proposal.reject", "speaker.request"})


@dataclass(frozen=True)
class Principal:
    actor_id: str
    role: str
    member_id: str | None = None


def require(condition: bool, code: str, message: str) -> None:
    if not condition:
        raise ContractError(code, message)


def clock(state: DOC) -> DOC:
    return {"elapsed_ms": state["elapsed_ms"], "used_ms": dict(state["used_ms"])}


def advance(state: DOC, milliseconds: int) -> DOC:
    if state["phase"] != "RUNNING" or milliseconds <= 0:
        return state
    used = dict(state["used_ms"])
    used[state["active_speaker"]] += milliseconds
    return {**state, "elapsed_ms": state["elapsed_ms"] + milliseconds, "used_ms": used}


def envelope(state: DOC, kind: str, payload: DOC, actor: str | None) -> DOC:
    first = kind == "session.created"
    return validate("EventEnvelope", {
        "schema_version": VERSION, "event_id": uuid4().hex,
        "session_id": state["session_id"], "seq": 1 if first else state["seq"] + 1,
        "t_session_ms": state["elapsed_ms"], "actor_id": actor, "plan_rev": state["plan_rev"],
        "state_rev": state["state_rev"] + int(kind in STRUCTURAL), "source": state["source"],
        "clock": clock(state), "type": kind, "payload": payload,
    })


def initialize(session_id: str, plan: DOC, mode: str, source: str, actor: str) -> DOC:
    require(plan["status"] == "FROZEN", "INVALID_STATE", "请先冻结讲稿版本")
    budget = {member["id"]: member["target_ms"] for member in plan["members"]}
    selected = {
        segment["id"]: next(variant["id"] for variant in segment["variants"]
                            if variant["kind"] == "full" and variant["status"] == "APPROVED")
        for segment in plan["segments"]
    }
    state = validate("SessionSnapshot", {
        "session_id": session_id, "plan_rev": plan["id"], "mode": mode, "source": source,
        "phase": "READY", "seq": 1, "state_rev": 0, "elapsed_ms": 0, "active_speaker": None,
        "identity_state": "UNKNOWN", "cursor": None, "track_state": "MANUAL", "slide_id": None,
        "selected_variants": selected, "budget_ms": budget, "used_ms": dict.fromkeys(budget, 0),
        "reserve_ms": plan["total_ms"] - sum(budget.values()),
        "coverage": {claim["id"]: {"status": "UNSEEN", "evidence_chunk_ids": [],
                                  "actor_id": None, "reason": ""} for claim in plan["claims"]},
        "started_segments": [], "proposal": None, "asr_state": "INIT",
        "record_audio": False, "audio_consent": False, "estimates": [], "identity_candidate": None,
    })
    return envelope(state, "session.created", {"snapshot": state}, actor)


def apply_event(state: DOC | None, event: DOC) -> DOC:
    kind, body = event["type"], event["payload"]
    if state is None:
        if kind != "session.created":
            raise ValueError("Event log does not start with session.created")
        state = deepcopy(body["snapshot"])
        if state["seq"] != 1 or state["state_rev"] != 0 or event["seq"] != 1:
            raise ValueError("Invalid initial sequence")
        return state
    if (kind == "session.created" or event["seq"] != state["seq"] + 1
            or event["state_rev"] != state["state_rev"] + int(kind in STRUCTURAL)
            or any(event[field] != state[field] for field in ("session_id", "plan_rev", "source"))
            or event["t_session_ms"] < state["elapsed_ms"]):
        raise ValueError("Invalid event sequence, version or session")

    next_state = dict(state)
    if kind == "session.phase":
        next_state.update(body)
        if state["phase"] == "READY" and body["phase"] == "RUNNING":
            next_state.update(identity_state="ACTIVE", identity_candidate=None)
    elif kind == "speaker.changed":
        next_state.update(active_speaker=body["speaker_id"], identity_state=body["identity_state"],
                          identity_candidate=None)
    elif kind == "identity.changed":
        next_state.update(identity_state=body["identity_state"], identity_candidate=body["candidate_id"])
    elif kind == "cursor.changed":
        next_state.update(cursor=body["segment_id"], started_segments=body["started_segments"],
                          track_state=body["track_state"])
    elif kind == "coverage.changed":
        next_state["coverage"] = {**state["coverage"], body["claim_id"]: body["record"]}
    elif kind in {"slide.changed", "proposal.changed", "schedule.applied", "eta.updated"}:
        next_state.update(body)
    elif kind == "tracking.changed":
        next_state["track_state"] = body["track_state"]
    elif kind == "asr.changed":
        next_state["asr_state"] = body["asr_state"]
    elif kind == "audio.consent_changed":
        next_state.update(audio_consent=body["allowed"], record_audio=body["record_audio"])
    elif kind == "session.recovered":
        next_state.update(phase="PAUSED", identity_state="UNKNOWN", identity_candidate=None,
                          track_state="MANUAL", asr_state="STOPPED", estimates=[])
    next_state.update(seq=event["seq"], state_rev=event["state_rev"], **event["clock"])
    return next_state


def replay(events: Iterable[DOC]) -> DOC:
    state = None
    for event in events:
        validate("EventEnvelope", event)
        state = apply_event(state, event)
    if state is None:
        raise ValueError("Session event log is empty")
    return state


class Transition:
    """Assemble an atomic batch without mutating the caller's snapshot."""

    def __init__(self, state: DOC, actor: str | None = None):
        self.state = state
        self.actor = actor
        self.events: list[DOC] = []

    def emit(self, kind: str, **payload) -> None:
        if (kind == "speaker.changed" and payload["speaker_id"] != self.state["active_speaker"]
                and self.state["audio_consent"]):
            self.emit("audio.consent_changed", allowed=False, record_audio=False)
        event = envelope(self.state, kind, payload, self.actor)
        self.state = apply_event(self.state, event)
        self.events.append(event)
        if kind in STRUCTURAL:
            self.expire_proposal()

    def expire_proposal(self) -> None:
        proposal = self.state["proposal"]
        if (proposal and proposal["status"] in PENDING and
                (proposal["basis_state_rev"] != self.state["state_rev"] or
                 proposal["expires_ms"] <= self.state["elapsed_ms"])):
            self.emit("proposal.changed", proposal={**proposal, "status": "EXPIRED"})


def record_result(command: DOC, state: DOC, error: ContractError | None, wrote: bool) -> DOC:
    return {
        "command_id": command["command_id"], "ok": error is None,
        "code": error.code if error else "OK", "message": str(error) if error else "",
        "current_state_rev": state["state_rev"], "event_seq": state["seq"] if wrote else None,
    }


def authorize(command: DOC, state: DOC, principal: Principal) -> None:
    require(command["session_id"] == state["session_id"], "NOT_FOUND", "会话不存在")
    require(command["actor_id"] == principal.actor_id, "FORBIDDEN", "操作者与凭证不匹配")
    require(principal.role == "HOST" or (
        principal.role == "MEMBER" and command["action"] in MEMBER_ACTIONS
    ), "FORBIDDEN", "该角色没有操作权限")


def check_revision(command: DOC, state: DOC) -> None:
    if command["action"] in {"proposal.approve", "proposal.reject", "proposal.withdraw"}:
        proposal = state["proposal"]
        if (proposal and proposal["id"] == command["payload"]["proposal_id"]
                and (proposal["status"] == "EXPIRED" or (
                    proposal["status"] in PENDING and proposal["expires_ms"] <= state["elapsed_ms"]
                ))):
            raise ContractError("PROPOSAL_EXPIRED", "提案已经过期")
    require(command["expected_state_rev"] == state["state_rev"], "REV_CONFLICT", "会话已更新，请重试")
    require(state["phase"] not in TERMINAL, "INVALID_STATE", "会话已经结束")


def mark_started(state: DOC, cursor: str | None) -> list[str]:
    started = list(state["started_segments"])
    if cursor and cursor not in started:
        started.append(cursor)
    return started


def manual(transition: Transition, plan: DOC, command: DOC, principal: Principal) -> None:
    state = transition.state
    action, payload = command["action"], command["payload"]
    phase = state["phase"]
    segments = {segment["id"]: segment for segment in plan["segments"]}

    if action == "session.ready":
        require(phase == "READY", "INVALID_STATE", "需要已准备的会话")
        return
    if action.startswith("session."):
        allowed, target = {
            "session.start": ({"READY"}, "RUNNING"),
            "session.pause": ({"RUNNING"}, "PAUSED"),
            "session.resume": ({"PAUSED"}, "RUNNING"),
            "session.end": ({"RUNNING", "PAUSED"}, "ENDED"),
            "session.abort": ({"READY", "RUNNING", "PAUSED"}, "ABORTED"),
        }[action]
        require(phase in allowed, "INVALID_STATE", "当前阶段不能执行该操作")
        speaker = payload.get("speaker_id", state["active_speaker"])
        cursor = payload.get("segment_id", state["cursor"])
        if action == "session.start":
            require(cursor in segments and segments[cursor]["speaker_id"] == speaker,
                    "CONSTRAINT_VIOLATION", "请选择该发言人负责的起始段")
        transition.emit("session.phase", phase=target, active_speaker=speaker, cursor=cursor,
                        started_segments=mark_started(state, cursor) if target == "RUNNING"
                        else state["started_segments"])
    elif action in {"speaker.set", "speaker.request"}:
        speaker = payload["speaker_id"]
        require(phase in {"RUNNING", "PAUSED"}, "INVALID_STATE", "会话尚未开始")
        require(speaker in state["budget_ms"], "CONSTRAINT_VIOLATION", "发言人不存在")
        if action == "speaker.request":
            require(speaker == principal.member_id, "FORBIDDEN", "只能申请自己发言")
            transition.emit("speaker.requested", **payload)
        else:
            transition.emit("speaker.changed", speaker_id=speaker, identity_state="ACTIVE",
                            reason=payload["reason"], evidence_chunk_ids=[])
    elif action == "cursor.set":
        cursor = payload["segment_id"]
        require(phase in {"RUNNING", "PAUSED"}, "INVALID_STATE", "会话尚未开始")
        require(cursor in segments, "CONSTRAINT_VIOLATION", "段落不存在")
        transition.emit("cursor.changed", segment_id=cursor, track_state="MANUAL",
                        started_segments=mark_started(state, cursor),
                        reason=payload["reason"], evidence_chunk_ids=[])
    elif action == "coverage.set":
        claim = payload["claim_id"]
        require(phase in {"RUNNING", "PAUSED"}, "INVALID_STATE", "会话尚未开始")
        require(claim in state["coverage"], "CONSTRAINT_VIOLATION", "论点不存在")
        transition.emit("coverage.changed", claim_id=claim, record={
            "status": payload["status"], "evidence_chunk_ids": [],
            "actor_id": principal.actor_id, "reason": payload["reason"],
        })
    elif action == "slide.set":
        slide = payload["slide_id"]
        require(slide is None or any(item["id"] == slide for item in plan["slides"]),
                "CONSTRAINT_VIOLATION", "公开页不存在")
        if slide != state["slide_id"]:
            transition.emit("slide.changed", slide_id=slide)
    elif action == "tracking.set":
        if payload["mode"] != state["track_state"]:
            transition.emit("tracking.changed", track_state=payload["mode"], reason="人工选择")
    elif action == "audio.consent":
        require(payload["allowed"] or not payload["record_audio"], "CONSTRAINT_VIOLATION",
                "处理音频需取得参与者同意")
        if (state["audio_consent"], state["record_audio"]) != (
            payload["allowed"], payload["record_audio"]
        ):
            transition.emit("audio.consent_changed", **payload)
    else:
        raise ContractError("INVALID_STATE", "当前功能不可用")
