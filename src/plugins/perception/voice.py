"""Opt-in speaker enrollment and cosine matching for a local private store."""

from dataclasses import dataclass, field
import hashlib
from itertools import islice
import json
from math import hypot, isfinite
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from threading import RLock

from .contract import Basis
from .runtime import InferenceLane


BYTES_PER_SECOND = 32000
MAX_PROFILES = 32
ID = re.compile(r"[A-Za-z0-9_.:-]{1,80}\Z")


def unit_vector(vector):
    values = tuple(float(value) for value in islice(vector, 4097))
    norm = hypot(*values)
    if not 1 <= len(values) <= 4096 or not isfinite(norm) or norm == 0:
        raise ValueError("invalid embedding")
    return tuple(value / norm for value in values)


def cosine(left, right):
    if len(left) != len(right):
        raise ValueError("incompatible embedding dimensions")
    return max(-1.0, min(1.0, sum(a * b for a, b in zip(left, right))))


def valid_pcm(pcm, minimum, maximum):
    return (isinstance(pcm, bytes) and len(pcm) % 2 == 0
            and minimum * BYTES_PER_SECOND <= len(pcm) <= maximum * BYTES_PER_SECOND)


@dataclass(frozen=True)
class VoiceSample:
    basis: Basis
    chunk_id: str
    pcm: bytes = field(repr=False)
    consented: bool = False


@dataclass(frozen=True)
class VoiceMatch:
    candidate_id: str | None
    score: float
    margin: float


def _key(identifier):
    if not isinstance(identifier, str) or ID.fullmatch(identifier) is None:
        raise ValueError("invalid local identifier")
    return hashlib.sha256(identifier.encode("ascii")).hexdigest()


class VoiceStore:
    """One writer per private namespace. Use owner-only ACLs on Windows."""

    def __init__(self, root, namespace, model_sha256):
        path = Path(root)
        if not path.is_absolute() or str(path).startswith("\\\\"):
            raise ValueError("voice store must be an absolute local path")
        root = path.resolve(strict=True)
        if not root.is_dir() or any((part / ".git").exists() for part in (root, *root.parents)):
            raise ValueError("voice store must be outside repositories")
        if not re.fullmatch(r"[a-f0-9]{64}", model_sha256):
            raise ValueError("voice model digest required")
        self._directory = root / _key(namespace)
        if self._directory.resolve() != self._directory:
            raise ValueError("voice namespace cannot redirect outside its root")
        self._directory.mkdir(mode=0o700, exist_ok=True)
        self.model_sha256 = model_sha256
        self.lock = RLock()
        self.generation = 0

    def _path(self, member):
        return self._directory / (_key(member) + ".json")

    def store(self, member, vector, generation):
        with self.lock:
            if generation != self.generation:
                return False
            path = self._path(member)
            temp = None
            try:
                with NamedTemporaryFile(mode="w", encoding="utf-8", delete=False, dir=self._directory,
                                        prefix=path.stem + ".", suffix=".tmp") as stream:
                    temp = Path(stream.name)
                    json.dump({"model_sha256": self.model_sha256, "embedding": vector}, stream, allow_nan=False)
                temp.replace(path)
            finally:
                if temp is not None:
                    temp.unlink(missing_ok=True)
            return True

    def delete(self, member):
        path = self._path(member)
        with self.lock:
            self.generation += 1
            path.unlink(missing_ok=True)
            for entry in self._directory.glob(path.stem + ".*.tmp"):
                entry.unlink(missing_ok=True)

    def _references(self, members):
        if len(members) > MAX_PROFILES:
            return
        for member in members:
            path = self._path(member)
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 128_000:
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if data["model_sha256"] == self.model_sha256:
                    yield member, unit_vector(data["embedding"])
            except (OSError, ValueError, KeyError, TypeError, OverflowError):
                continue


class LocalVoice:
    def __init__(self, store, encoder, *, lane=None):
        self.store = store
        self.encoder = encoder
        self.lane = lane if lane is not None else InferenceLane()
        if getattr(encoder, "sha256", store.model_sha256) != store.model_sha256:
            raise ValueError("voice enrollment store belongs to a different model")

    def enroll(self, member, pcm, *, consented=False, timeout_seconds=10):
        if consented is not True:
            raise PermissionError("explicit speaker opt-in required")
        if not valid_pcm(pcm, 20, 40):
            raise ValueError("enrollment needs 20 to 40 seconds of 16 kHz mono PCM")
        _key(member)
        with self.store.lock:
            generation = self.store.generation
        status, vector = self.lane.run(lambda: unit_vector(self.encoder(pcm)), timeout_seconds)
        return status == "READY" and self.store.store(member, vector, generation)

    def withdraw(self, member):
        self.store.delete(member)

    def delete(self, member):
        self.store.delete(member)

    def match(self, pcm, members, *, threshold, min_margin, timeout_seconds):
        if not valid_pcm(pcm, 1, 12) or not 0 <= threshold <= 1 or not 0 <= min_margin <= 1:
            return "UNAVAILABLE", None
        if len(members) > MAX_PROFILES:
            return "UNAVAILABLE", None
        if not self.store.lock.acquire(blocking=False):
            return "BUSY", None
        try:
            generation = self.store.generation
        finally:
            self.store.lock.release()

        def compare():
            vector = unit_vector(self.encoder(pcm))
            with self.store.lock:
                if self.store.generation != generation:
                    return None
                scores = sorted(((cosine(vector, ref), member) for member, ref in self.store._references(members)
                                 if len(vector) == len(ref)), reverse=True)
            if not scores:
                return None
            score, best = scores[0]
            margin = min(1., max(0., score - max(0., scores[1][0] if len(scores) > 1 else 0.)))
            candidate = best if score >= threshold and margin >= min_margin else None
            return VoiceMatch(candidate, max(0., score), margin)

        status, match = self.lane.run(compare, timeout_seconds)
        if not self.store.lock.acquire(blocking=False):
            return "BUSY", None
        try:
            if self.store.generation != generation:
                return "UNAVAILABLE", None
        finally:
            self.store.lock.release()
        return status, match
