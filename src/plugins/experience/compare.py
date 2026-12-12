"""C04 claim-level comparison of two authorized rounds in the same project."""
from .timeline import Record, ordered_events


def _duration(ids: list[str], chunks: dict[str, Record]) -> int | None:
    """Wall time spanned by the union of the cited final chunks."""
    if not ids or any(key not in chunks for key in ids):
        return None
    ranges = sorted((chunks[key]["start_ms"], chunks[key]["end_ms"]) for key in ids)
    total = end = 0
    for start, stop in ranges:
        if stop <= start:
            return None
        total += max(0, stop - max(end, start))
        end = max(end, stop)
    return total


def _claim_stats(bundle: Record) -> dict[str, Record]:
    stats = {}
    for claim in bundle["plan"]["claims"]:
        if claim["id"] in stats:
            raise ValueError("Duplicate claim ID")
        stats[claim["id"]] = {
            "text": claim["text"], "mandatory": claim["mandatory"], "status": "UNSEEN",
            "duration_ms": None, "evidence": [], "repeat_count": 0,
        }
    chunks = {}
    seen = {key: set() for key in stats}
    for event in ordered_events(bundle):
        payload = event["payload"]
        if event["type"] == "speech.final":
            chunk = payload["chunk"]
            chunks[chunk["chunk_id"]] = chunk
        elif event["type"] == "coverage.changed":
            key, record = payload["claim_id"], payload["record"]
            if key not in stats:
                raise ValueError("Coverage references an unknown claim")
            stat = stats[key]
            ids = list(dict.fromkeys(record["evidence_chunk_ids"]))
            evidence = [item for item in ids if item in chunks]
            # One further coverage event can cite several overlapping chunks.
            if (stat["status"] == record["status"] == "COVERED"
                    and any(item not in seen[key] for item in evidence)):
                stat["repeat_count"] += 1
            seen[key].update(evidence)
            stat.update(status=record["status"], evidence=evidence, duration_ms=_duration(ids, chunks))
    return stats


def _classification(first: Record | None, second: Record | None) -> str:
    if first is None or second is None or "UNCERTAIN" in (first["status"], second["status"]):
        return "unknown"
    if second["status"] == "COVERED":
        if first["status"] != "COVERED":
            return "improved"
        if second["repeat_count"] > first["repeat_count"]:
            return "repeated"
    elif first["status"] == "COVERED":
        return "missing" if second["mandatory"] else "regressed"
    return "unchanged"


def _row(first_id: str | None, second_id: str | None,
         first: Record | None, second: Record | None) -> Record:
    row = {
        "first_claim_id": first_id, "second_claim_id": second_id,
        "classification": _classification(first, second), "delta_ms": None,
    }
    for prefix, stats in (("first", first), ("second", second)):
        for field in ("status", "duration_ms", "repeat_count", "mandatory"):
            row[f"{prefix}_{field}"] = stats[field] if stats else None
        row[f"{prefix}_evidence"] = stats["evidence"] if stats else []
    if first is None or second is None:
        row["reason"] = "revision claim cannot be mapped"
    elif first["duration_ms"] is not None and second["duration_ms"] is not None:
        row["delta_ms"] = second["duration_ms"] - first["duration_ms"]
    return row


def compare_replays(first: Record, second: Record,
                    explicit_mapping: dict[str, str | None] | None = None) -> Record:
    """Map second-round IDs to first-round IDs. A null value explicitly skips a match."""
    if first["plan"]["project_id"] != second["plan"]["project_id"]:
        raise ValueError("Cannot compare different projects")
    a, b = _claim_stats(first), _claim_stats(second)
    mapping = dict(explicit_mapping or {})
    reserved = set()
    for new_id, old_id in mapping.items():
        if new_id not in b or (old_id is not None and (old_id not in a or old_id in reserved)):
            raise ValueError("Expected one-to-one mappings between existing claims")
        if old_id is not None:
            reserved.add(old_id)
    rows = []
    for key in sorted(b):
        # Reserve all manual matches before trying any automatic ones. A reused
        # identifier alone cannot establish continuity after a text replacement.
        if key not in mapping and key in a and key not in reserved and a[key]["text"] == b[key]["text"]:
            mapping[key] = key
            reserved.add(key)
        old_id = mapping.get(key)
        rows.append(_row(old_id, key, a.get(old_id), b[key]))
    for key in sorted(a.keys() - reserved):
        rows.append(_row(key, None, a[key], None))

    totals = dict.fromkeys(("improved", "regressed", "unchanged", "missing", "repeated", "unknown"), 0)
    for row in rows:
        totals[row["classification"]] += 1
    return {
        "source": "SIMULATION" if "SIMULATION" in (first["source"], second["source"]) else "REAL",
        "comparison_basis": "claim_id_or_explicit_mapping",
        "rows": rows, "totals": totals, "unknown_count": totals["unknown"],
    }
