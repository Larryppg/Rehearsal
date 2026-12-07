"""Serialize room commands and persist every accepted batch before publishing."""
from collections.abc import Callable
from threading import RLock
from time import monotonic_ns
from uuid import uuid4

from rehearsal_core import (
    Principal, Transition, advance, apply_event, authorize, check_revision, initialize, manual,
    record_result, require,
)
from src.packages.contracts import ContractError, DOC, validate

from .storage import Repository, encode


class Rooms:
    def __init__(self, repo: Repository, *, clock_ms: Callable[[], int] | None = None):
        self.repo = repo
        self.lock = RLock()
        self.now = clock_ms or (lambda: monotonic_ns() // 1_000_000)
        self.anchors: dict[str, int] = {}
        self.publish: Callable[[list[DOC], DOC], None] = lambda events, state: None

    def snapshot(self, room_id: str, at: int | None = None) -> DOC:
        with self.lock:
            state = self.repo.snapshot(room_id)
            require(state is not None, "NOT_FOUND", "会话不存在")
            at = self.now() if at is None else at
            return advance(state, at - self.anchors.get(room_id, at))

    def create(self, plan: DOC, data: DOC, actor: Principal) -> DOC:
        with self.lock, self.repo.write():
            event = initialize(uuid4().hex, plan, data["mode"], data["source"], actor.actor_id)
            state = apply_event(None, event)
            self.repo.write_room(state, [event], new=True)
        return state

    def _committed(self, transition: Transition, at: int) -> None:
        state = transition.state
        if state["phase"] == "RUNNING":
            self.anchors[state["session_id"]] = at
        else:
            self.anchors.pop(state["session_id"], None)
        if transition.events:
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
            self._committed(transition, at)
            return result

    def apply_command(self, transition: Transition, plan: DOC, command: DOC, actor: Principal):
        manual(transition, plan, command, actor)

    def checkpoint(self) -> None:
        with self.lock:
            at = self.now()
            for stored in self.repo.running():
                state = self.snapshot(stored["session_id"], at)
                transition = Transition(state)
                transition.expire_proposal()
                with self.repo.write():
                    self.repo.write_room(transition.state, transition.events)
                self._committed(transition, at)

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
