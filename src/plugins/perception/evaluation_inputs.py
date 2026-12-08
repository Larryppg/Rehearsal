"""Session-level partitions and strict local evaluation inputs."""

import hashlib
import json
from pathlib import Path
import re
import wave


ID = re.compile(r"[A-Za-z0-9_.:-]{1,80}\Z")
WINDOW_FIELDS = {
    "source", "session_id", "recording_id", "context", "chunk", "segment_id",
    "speaker_id", "speaker_evaluable", "covered_claim_ids", "scenario", "wav",
}


class DatasetError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise DatasetError(message)


def identifier(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def session_split(sessions, seed="rehearsal-b-v1"):
    """Deterministic one-third holdout, with whole sessions as the unit."""
    unique = set(sessions)
    require(len(unique) >= 2, "at least two independent sessions are required")
    ordered = sorted(unique, key=lambda key: (hashlib.sha256(f"{seed}\0{key}".encode()).digest(), key))
    heldout_count = max(1, len(ordered) // 3)
    return {key: "heldout" if i < heldout_count else "dev" for i, key in enumerate(ordered)}


def local_file(root, name):
    require(isinstance(name, str) and bool(name), "invalid local file reference")
    relative = Path(name)
    require(not relative.anchor and ".." not in relative.parts, "file must be inside dataset")
    path = (root / relative).resolve()
    require(path.is_relative_to(root) and path.is_file(), "file must be inside dataset")
    return path


def _unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON field")
    return result


def json_lines(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line, object_pairs_hook=_unique_fields) for line in stream if line.strip()]


def _content_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def read_pcm(path, *, max_seconds):
    """Bound reads of consented 16 kHz mono signed PCM. Never retain a copy."""
    with wave.open(str(path), "rb") as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (16000, 1, 2),
                "expected 16 kHz mono 16-bit WAV")
        frames = wav.getnframes()
        require(0 < frames <= 16000 * max_seconds, "WAV duration outside supported window")
        pcm = wav.readframes(frames)
        require(len(pcm) == 2 * frames, "truncated WAV")
        return pcm


def load_windows(root, source, validate):
    root = Path(root).resolve()
    rows = json_lines(local_file(root, "windows.jsonl"))
    require(bool(rows), "empty evaluation dataset")
    seen = set()
    recordings = {}
    recording_paths = {}
    recordings_by_content = {}
    for row in rows:
        require(isinstance(row, dict) and WINDOW_FIELDS == row.keys(), "invalid annotation fields")
        require(row["source"] == source, "dataset source mismatch")
        for key in ("session_id", "recording_id", "scenario"):
            require(identifier(row[key]), "invalid annotation identifier")
        for key in ("segment_id", "speaker_id"):
            require(row[key] is None or identifier(row[key]), "invalid label identifier")
        require(type(row["speaker_evaluable"]) is bool, "invalid speaker eligibility")
        claims = row["covered_claim_ids"]
        require(isinstance(claims, list) and all(map(identifier, claims)) and len(set(claims)) == len(claims),
                "invalid claim labels")
        require(recordings.setdefault(row["recording_id"], row["session_id"]) == row["session_id"],
                "a recording cannot belong to multiple sessions")
        chunk = row["chunk"]
        validate("TranscriptChunk", chunk)
        require(chunk["kind"] == "final" and 0 < chunk["active_speech_ms"] <= chunk["end_ms"] - chunk["start_ms"],
                "evaluation windows must be labeled positive-duration finals")
        key = row["session_id"], chunk["chunk_id"]
        require(key not in seen, "duplicate evaluation window")
        seen.add(key)
        context = json.loads(local_file(root, row["context"]).read_text(encoding="utf-8"),
                             object_pairs_hook=_unique_fields)
        validate("AlignmentContext", context)
        if source == "SIMULATION":
            require(row["wav"] is None, "synthetic dataset must omit audio")
            context["snapshot"]["session_id"] = row["session_id"]
        require(context["snapshot"]["session_id"] == row["session_id"] and context["snapshot"]["source"] == source,
                "context session or source mismatch")
        require(context["snapshot"]["plan_rev"] == context["plan"]["id"], "context plan mismatch")
        for label, items in (("segment_id", "segments"), ("speaker_id", "members")):
            require(row[label] is None or row[label] in {item["id"] for item in context["plan"][items]},
                    "label not in plan")
        require(set(claims) <= {claim["id"] for claim in context["plan"]["claims"]}, "claim label not in plan")
        row["context"] = context
        if row["wav"] is not None:
            wav = local_file(root, row["wav"])
            require(context["snapshot"]["audio_consent"] is True, "evaluation audio consent required")
            if wav not in recording_paths:
                recording_paths[wav] = _content_digest(wav)
            require(recordings_by_content.setdefault(recording_paths[wav], row["recording_id"]) == row["recording_id"],
                    "audio content cannot belong to multiple recordings")
            row["wav"] = wav
    return sorted(rows, key=lambda r: (r["session_id"], r["chunk"]["end_ms"], r["chunk"]["chunk_id"]))


def load_enrollment(root, windows):
    root = Path(root).resolve()
    rows = json_lines(local_file(root, "enrollment.jsonl"))
    require(bool(rows), "voice comparison requires independent enrollment recordings")
    recordings = {row["recording_id"] for row in windows}
    paths = {row["wav"] for row in windows}
    digests = {_content_digest(path) for path in paths - {None}}
    people = set()
    for row in rows:
        require(isinstance(row, dict) and row.keys() == {"speaker_id", "recording_id", "wav", "consented"},
                "invalid enrollment fields")
        speaker, recording = row["speaker_id"], row["recording_id"]
        require(identifier(speaker) and identifier(recording) and row["consented"] is True,
                "enrollment requires an identifier and consent")
        path = local_file(root, row["wav"])
        digest = _content_digest(path)
        require(speaker not in people and recording not in recordings and path not in paths and digest not in digests,
                "enrollment references must be independent of evaluation windows")
        people.add(speaker)
        recordings.add(recording)
        paths.add(path)
        digests.add(digest)
        yield speaker, path
