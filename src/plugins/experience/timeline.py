"""C03 read-only timeline projections for authorized host ReplayBundles."""
from typing import Any

Record = dict[str, Any]
LANES = ("phase", "speaker", "speech", "coverage", "slide", "eta", "intervention", "gap", "media")
EVENT_LANES = {
    "session.created": "phase", "session.phase": "phase", "session.recovered": "gap",
    "speaker.changed": "speaker", "speaker.requested": "speaker", "identity.changed": "speaker",
    "speech.final": "speech",
    "coverage.changed": "coverage", "slide.changed": "slide", "eta.updated": "eta", "audio.gap": "gap",
}


def ordered_events(bundle: Record) -> list[Record]:
    """Reject ambiguous identities before linking evidence or combining two rounds."""
    events = sorted(bundle["events"], key=lambda event: event["seq"])
    if not events:
        return []
    ids, chunks = set(), set()
    if events[0]["type"] != "session.created":
        raise ValueError("Missing initial snapshot")
    initial = events[0]["payload"]["snapshot"]
    if (initial["source"] != bundle["source"] or initial["plan_rev"] != bundle["plan"]["id"]
            or events[0]["state_rev"] != 0):
        raise ValueError("Inconsistent initial snapshot")
    revision = elapsed = 0
    for seq, event in enumerate(events, 1):
        if (event["seq"] != seq or event["event_id"] in ids
                or (seq > 1 and event["type"] == "session.created")
                or event["t_session_ms"] < elapsed
                or event["state_rev"] - revision not in (0, 1)
                or event["session_id"] != initial["session_id"]
                or event["plan_rev"] != bundle["plan"]["id"]
                or event["source"] != bundle["source"]):
            raise ValueError("Inconsistent replay events")
        revision, elapsed = event["state_rev"], event["t_session_ms"]
        ids.add(event["event_id"])
        if event["type"] == "speech.final":
            chunk = event["payload"]["chunk"]
            if chunk["kind"] != "final" or chunk["chunk_id"] in chunks:
                raise ValueError("Invalid or duplicate transcript evidence")
            chunks.add(chunk["chunk_id"])
    return events


def _entry(event: Record) -> Record:
    kind, payload = event["type"], event["payload"]
    entry = {
        "event_id": event["event_id"], "seq": event["seq"], "t_ms": event["t_session_ms"],
        "lane": EVENT_LANES.get(kind, "intervention"), "label": f"event:{kind}",
        "source": event["source"], "evidence_refs": [event["event_id"]],
    }
    if kind == "session.phase":
        entry.update(label=f"phase:{payload['phase']}", speaker_id=payload["active_speaker"],
                     cursor=payload["cursor"])
    elif kind == "speech.final":
        chunk = payload["chunk"]
        key, start, end = chunk["chunk_id"], chunk["start_ms"], chunk["end_ms"]
        entry.update(label=f"speech:{key}", speaker_id=payload["confirmed_speaker"], chunk_id=key,
                     t_ms=start, start_ms=start, end_ms=end, duration_ms=max(0, end - start),
                     evidence_refs=[key, event["event_id"]])
    elif kind == "coverage.changed":
        key, record = payload["claim_id"], payload["record"]
        entry.update(label=f"coverage:{key}:{record['status']}", claim_id=key,
                     status=record["status"], evidence_refs=[*record["evidence_chunk_ids"], event["event_id"]])
    elif kind == "speaker.changed":
        entry.update(speaker_id=payload["speaker_id"], identity_state=payload["identity_state"],
                     evidence_refs=[*payload["evidence_chunk_ids"], event["event_id"]])
    elif kind == "speaker.requested":
        entry.update(requested_speaker=payload["speaker_id"])
    elif kind == "identity.changed":
        entry.update(identity_state=payload["identity_state"], candidate_id=payload["candidate_id"])
    elif kind == "slide.changed":
        entry.update(slide_id=payload["slide_id"])
    elif kind == "eta.updated":
        entry.update(estimates=payload["estimates"])
    elif kind == "audio.gap":
        start, end = payload["start_ms"], payload["end_ms"]
        entry.update(t_ms=start, start_ms=start, end_ms=end, duration_ms=max(0, end - start))
    elif kind == "cursor.changed":
        entry.update(cursor=payload["segment_id"],
                     evidence_refs=[*payload["evidence_chunk_ids"], event["event_id"]])
    return entry


def build_timeline(bundle: Record) -> Record:
    """Return references and time ranges without copying transcript text or asset paths."""
    events = ordered_events(bundle)
    entries = sorted(map(_entry, events), key=lambda e: (e["t_ms"], e["seq"]))
    redactions = [e["payload"]["media_ids"] for e in events if e["type"] == "privacy.redacted"]
    removed = {key for keys in redactions for key in keys}
    media = []
    for track in sorted(bundle["media"], key=lambda m: (m["start_ms"], m["id"])):
        key, kind = track["id"], track["kind"]
        available = (track["available"] is True and key not in removed
                     and (not bundle["redacted"] or bool(redactions))
                     and track["end_ms"] > track["start_ms"])
        media.append({
            "lane": "media", "media_id": key, "kind": kind, "label": f"media:{kind}:{key}",
            "t_ms": track["start_ms"], "start_ms": track["start_ms"], "end_ms": track["end_ms"],
            "available": available,
        })
    playable = any(m["available"] and m["kind"] == "audio" for m in media)
    return {
        "source": bundle["source"], "redacted": bundle["redacted"] or bool(redactions),
        "simulation": bundle["source"] == "SIMULATION",
        "duration_ms": max([0] + [e["t_session_ms"] for e in events]
                           + [e.get("end_ms", 0) for e in entries] + [m["end_ms"] for m in media]),
        "lanes": list(LANES), "entries": entries, "media": media,
        "media_status": "available" if playable else "missing_or_unavailable",
    }


def nearest_entry(timeline: Record, t_ms: int, lane: str | None = None) -> Record | None:
    if lane == "media":
        return min(timeline["media"], key=lambda m: (
            max(0, m["start_ms"] - t_ms, t_ms - m["end_ms"] + 1), m["media_id"],
        ), default=None)
    candidates = (e for e in timeline["entries"] if lane is None or e["lane"] == lane)
    return min(candidates, key=lambda e: (abs(e["t_ms"] - t_ms), e["seq"]), default=None)
