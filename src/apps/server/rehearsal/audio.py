"""Isolated PCM ingestion with mandatory authorization and a bounded decode queue."""
import asyncio
from contextlib import suppress
from dataclasses import dataclass
import json
import os
from pathlib import Path

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from rehearsal_core import Principal, Transition, require
from rehearsal_speech import SherpaSpeech, available, packet
from src.packages.contracts import ContractError, validate

from .media import Recording
from .security import origin_allowed

router = APIRouter()
LOCAL_PROVIDERS = {"sherpa_onnx": SherpaSpeech}
TEST_AUDIO_SOURCE = "test-audio-file"


@dataclass
class Lease:
    epoch: int
    start_ms: int
    revoked: bool = False


class Audio:
    def __init__(self, rooms, control, data_root: Path):
        self.rooms = rooms
        self.control = control
        self.media_root = data_root / "recordings"
        self.model = Path(os.getenv("ASR_MODEL_DIR", "models/zipformer-zh-en")).resolve()
        self.threads = min(8, max(1, int(os.getenv("ASR_THREADS", "2"))))
        self.provider = LOCAL_PROVIDERS.get(os.getenv("ASR_PROVIDER", "sherpa_onnx"))
        self.leases: dict[str, Lease] = {}
        self.sequence = 0

    def healthy(self) -> bool:
        return self.provider is not None and available(self.model)

    def on_commit(self, events: list[dict], state: dict) -> None:
        lease = self.leases.get(state["session_id"])
        if lease and any(e["type"] == "audio.consent_changed" for e in events):
            lease.revoked = True

    def permitted(self, room: str, lease: Lease | None = None):
        state = self.rooms.snapshot(room)
        require(state["phase"] == "RUNNING" and state["audio_consent"],
                "FORBIDDEN", "请先征得参与者同意，再开始演讲和采音")
        if lease is not None:
            require(not lease.revoked, "FORBIDDEN", "采音授权已变更，请重新开启")
            require(self.leases.get(room) == lease, "INVALID_STATE", "音频连接已变更")
        return state

    def mark(self, room: str, status: str, reason: str, gap: dict | None = None) -> None:
        def apply(change: Transition):
            if change.state["asr_state"] != status:
                change.emit("asr.changed", asr_state=status, reason=reason)
            if gap is not None:
                change.emit("audio.gap", **gap, reason=reason)
            if status in {"UNAVAILABLE", "DEGRADED", "STOPPED"} and change.state["track_state"] != "MANUAL":
                change.emit("tracking.changed", track_state="MANUAL", reason=reason)
        self.rooms.observe(room, apply)

    def outputs(self, room: str, lease: Lease, chunks: list[dict], final_ids: set[str]) -> None:
        self.permitted(room, lease)
        for raw in chunks:
            chunk = validate("TranscriptChunk", raw)
            if chunk["kind"] == "partial":
                self.control.ephemeral(room, "speech.partial", chunk["text"])
            elif chunk["chunk_id"] not in final_ids:
                final_ids.add(chunk["chunk_id"])
                self.rooms.speech(room, chunk)


@router.websocket("/sessions/{room}/audio")
async def capture(ws: WebSocket, room: str):
    if not origin_allowed(ws.headers, ws.url.scheme):
        await ws.close(code=4403)
        return
    await ws.accept()
    app = ws.app.state
    audio = app.audio
    lease = None
    provider = None
    source_id = "microphone"
    recording = None
    processed = 0
    receiving = 0
    result_ids: set[str] = set()
    connect_clock = 0
    failure = None

    try:
        auth = validate("WsAuth", await asyncio.wait_for(ws.receive_json(), 5))
        token = auth["token"]
        app.credentials.authenticate(token, room, host_only=True)
        state = audio.permitted(room)
        if not audio.healthy():
            audio.mark(room, "UNAVAILABLE", "本地语音模型尚未就绪，手动模式可用")
            raise ContractError("PROVIDER_UNAVAILABLE", "本地语音模型尚未就绪")
        require(room not in audio.leases, "INVALID_STATE", "当前已有主持端采音")
        audio.sequence += 1
        lease = Lease(audio.sequence, state["elapsed_ms"])
        connect_clock = lease.start_ms
        audio.leases[room] = lease
        await ws.send_json({"kind": "audio.ready", "epoch": lease.epoch})
        start = validate("AudioStart", await asyncio.wait_for(ws.receive_json(), 5))
        require(start["epoch"] == lease.epoch, "INVALID_STATE", "音频代次不匹配")
        source_id = start["source_id"]
        state = audio.permitted(room, lease)
        provider = await asyncio.to_thread(audio.provider, audio.model, audio.threads, state["elapsed_ms"])
        state = audio.permitted(room, lease)
        connect_clock = state["elapsed_ms"]
        provider.origin = connect_clock
        provider.start(source_id, lease.epoch)
        audio.mark(room, "STREAMING", "本地语音识别已连接")
        await ws.send_json({"kind": "audio.started", "epoch": lease.epoch, "start_ms": connect_clock})
        queue = asyncio.Queue(maxsize=20)

        async def receiver():
            nonlocal receiving
            while True:
                message = await asyncio.wait_for(ws.receive(), 3)
                if message["type"] == "websocket.disconnect":
                    raise WebSocketDisconnect(message.get("code", 1000))
                audio.permitted(room, lease)
                if message.get("text"):
                    if json.loads(message["text"]) == {"kind": "audio.stop"}:
                        await queue.put(None)
                        return
                    raise ValueError("Unexpected audio control message")
                _, offset, pcm = packet(message.get("bytes") or b"")
                if offset < receiving:
                    continue
                active_clock = audio.rooms.snapshot(room)["elapsed_ms"] - connect_clock
                require(offset // 16 <= active_clock + 2000, "BAD_SCHEMA", "音频时钟超出会话时间")
                if queue.full():
                    queue.get_nowait()
                receiving = offset + len(pcm) // 2
                queue.put_nowait((offset, pcm))

        async def consumer():
            nonlocal processed, recording
            while True:
                frame = await asyncio.wait_for(queue.get(), 3)
                app.credentials.authenticate(token, room, host_only=True)
                snapshot = audio.permitted(room, lease)
                if frame is None:
                    audio.outputs(room, lease, await asyncio.to_thread(provider.flush), result_ids)
                    return
                offset, pcm = frame
                keep_recording = snapshot["record_audio"] and source_id != TEST_AUDIO_SOURCE
                if offset != processed:
                    gap = {"source_id": source_id, "epoch": lease.epoch,
                           "start_ms": connect_clock + processed // 16, "end_ms": connect_clock + offset // 16}
                    audio.mark(room, "DEGRADED", "音频丢帧，已重置识别", gap)
                    if recording:
                        recording.finish(audio.rooms.repo, room)
                        recording = None
                    audio.mark(room, "STREAMING", "已恢复音频输入")
                elif recording is not None and not keep_recording:
                    recording.finish(audio.rooms.repo, room)
                    recording = None
                if keep_recording:
                    if recording is None:
                        recording = Recording(audio.media_root, room, connect_clock + offset // 16)
                    recording.append(pcm, connect_clock + (offset + len(pcm) // 2) // 16)
                result = await asyncio.to_thread(provider.accept, pcm, offset)
                audio.outputs(room, lease, result, result_ids)
                processed = offset + len(pcm) // 2

        reader = asyncio.create_task(receiver())
        worker = asyncio.create_task(consumer())
        try:
            done, _ = await asyncio.wait([reader, worker], return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
            if reader in done:
                await worker
            await ws.send_json({"kind": "audio.stopped"})
        finally:
            for task in (reader, worker):
                task.cancel()
            await asyncio.gather(reader, worker, return_exceptions=True)
    except ContractError as exc:
        failure = exc
    except (TimeoutError, WebSocketDisconnect):
        if lease:
            failure = ContractError("PROVIDER_UNAVAILABLE", "音频连接中断")
    except (ValueError, RuntimeError, OSError, ImportError):
        failure = ContractError("PROVIDER_UNAVAILABLE", "本地语音识别无法继续")
    finally:
        if lease and audio.leases.get(room) == lease:
            audio.leases.pop(room, None)
            if recording:
                recording.finish(audio.rooms.repo, room)
            gap = None
            if failure and failure.code != "FORBIDDEN":
                last = connect_clock + processed // 16
                gap = {"source_id": source_id, "epoch": lease.epoch, "start_ms": last,
                       "end_ms": max(last, audio.rooms.snapshot(room)["elapsed_ms"])}
            audio.mark(room, "DEGRADED" if gap else "STOPPED",
                       str(failure) if failure else "采音已停止", gap)
        with suppress(RuntimeError, WebSocketDisconnect):
            if failure:
                await ws.send_json({"kind": "error", "code": failure.code, "message": str(failure)})
            await ws.close(code=4403 if failure and failure.code == "FORBIDDEN" else 1000)
