"""Authenticate and stream control events over role-scoped WebSocket connections."""
import asyncio
from collections import defaultdict
from contextlib import suppress
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from rehearsal_core import Principal, require
from src.packages.contracts import ContractError, DOC, validate

from .projection import view_for
from .security import origin_allowed

router = APIRouter()


class ControlStreams:
    def __init__(self, rooms):
        self.rooms = rooms
        self.listeners: dict[str, dict[asyncio.Queue, Principal]] = defaultdict(dict)

    def publish(self, events: list[DOC], state: DOC) -> None:
        listeners = self.listeners.get(state["session_id"])
        if not listeners:
            return
        plan = self.rooms.repo.plan(state["plan_rev"])
        for queue, actor in list(listeners.items()):
            if queue.full():
                while not queue.empty():
                    queue.get_nowait()
                queue.put_nowait(None)
                continue
            if actor.role == "HOST":
                batch = [{"kind": "event", "event": event} for event in events]
            else:
                batch = [{
                    "kind": "event.redacted", "seq": event["seq"], "source": event["source"],
                    "t_session_ms": event["t_session_ms"],
                } for event in events[:-1]]
                last = events[-1]
                batch.append({"kind": "view.updated", "seq": last["seq"],
                              "t_session_ms": last["t_session_ms"], "view": view_for(state, plan, actor)})
            queue.put_nowait(batch)

    def snapshot(self, room: str, actor: Principal) -> DOC:
        state = self.rooms.snapshot(room)
        plan = self.rooms.repo.plan(state["plan_rev"])
        return {"kind": "snapshot", "view": view_for(state, plan, actor)}

    def ephemeral(self, room: str, kind: str, text: str) -> None:
        for queue, actor in self.listeners.get(room, {}).items():
            if actor.role == "HOST" and not queue.full():
                queue.put_nowait([{"kind": kind, "text": text}])


@router.websocket("/sessions/{room}/ws")
async def connect(ws: WebSocket, room: str):
    if not origin_allowed(ws.headers, ws.url.scheme):
        await ws.close(code=4403)
        return
    await ws.accept()
    app = ws.app.state
    streams = app.control
    queue = asyncio.Queue(maxsize=64)
    try:
        auth = validate("WsAuth", await asyncio.wait_for(ws.receive_json(), 5))
        token = auth["token"]
        actor = app.credentials.authenticate(token, room).actor
        with app.rooms.lock:
            initial = streams.snapshot(room, actor)
            streams.listeners[room][queue] = actor
        await ws.send_json(initial)

        async def writer():
            while True:
                batch = await queue.get()
                app.credentials.authenticate(token, room)
                for message in batch if batch is not None else [streams.snapshot(room, actor)]:
                    await ws.send_json(message)

        async def reader():
            while True:
                request = await ws.receive_json()
                app.credentials.authenticate(token, room)
                if not isinstance(request, dict):
                    raise ContractError("BAD_SCHEMA", "请求必须是 JSON 对象")
                kind = request.get("kind")
                if kind == "ping":
                    snap = app.rooms.snapshot(room)
                    queue.put_nowait([{"kind": "pong", "seq": snap["seq"], "elapsed_ms": snap["elapsed_ms"]}])
                elif kind == "snapshot.request":
                    queue.put_nowait([streams.snapshot(room, actor)])
                elif kind == "command":
                    command = validate("Command", request.get("command"))
                    require(command["session_id"] == room, "BAD_SCHEMA", "会话编号不匹配")
                    result = app.rooms.command(command, actor)
                    queue.put_nowait([{"kind": "result", "result": result}])
                else:
                    queue.put_nowait([{"kind": "error", "code": "BAD_SCHEMA", "message": "未知控制消息"}])

        tasks = [asyncio.create_task(coroutine()) for coroutine in (writer, reader)]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
    except (WebSocketDisconnect, asyncio.CancelledError):
        pass
    except (ContractError, TimeoutError, json.JSONDecodeError, asyncio.QueueFull) as exc:
        code = {"UNAUTHENTICATED": 4401, "FORBIDDEN": 4403}.get(getattr(exc, "code", ""), 4400)
        with suppress(RuntimeError, WebSocketDisconnect):
            await ws.send_json({"kind": "error", "code": getattr(exc, "code", "BAD_SCHEMA"),
                                "message": str(exc) if isinstance(exc, ContractError) else "连接请求无效"})
            await ws.close(code=code)
    finally:
        listeners = streams.listeners.get(room, {})
        listeners.pop(queue, None)
        if not listeners:
            streams.listeners.pop(room, None)
