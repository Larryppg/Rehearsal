"""Local consent-based media storage."""
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
import wave

from .storage import encode


class Recording:
    def __init__(self, root: Path, room: str, start_ms: int):
        self.id = uuid4().hex
        self.directory = root / room
        self.directory.mkdir(parents=True, exist_ok=True)
        self.staging = self.directory / (self.id + ".partial")
        self.final = self.directory / (self.id + ".wav")
        self.source = wave.open(str(self.staging), "wb")
        self.source.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        self.start_ms = self.end_ms = start_ms

    def append(self, pcm: bytes, end_ms: int) -> None:
        self.source.writeframesraw(pcm)
        self.end_ms = end_ms

    def finish(self, repo, room: str) -> None:
        self.source.close()
        if self.start_ms >= self.end_ms:
            self.staging.unlink(missing_ok=True)
            return
        index = {"id": self.id, "kind": "audio", "start_ms": self.start_ms, "end_ms": self.end_ms,
                 "available": True, "asset_ref": self.id}
        self.staging.replace(self.final)
        try:
            repo.db.execute("INSERT INTO media VALUES (?, ?, ?)", (room, self.id, encode(index)))
        except BaseException:
            self.final.unlink(missing_ok=True)
            raise


@contextmanager
def stage_removal(root: Path, room: str):
    directory = root / room
    staged = []
    try:
        if directory.is_dir():
            for path in directory.iterdir():
                if path.is_file() and path.suffix in {".wav", ".partial"}:
                    target = path.with_name(path.name + ".redacted")
                    path.replace(target)
                    staged.append((path, target))
        yield
    except BaseException:
        for original, target in reversed(staged):
            target.replace(original)
        raise
    if directory.is_dir():
        for path in directory.glob("*.redacted"):
            path.unlink()
