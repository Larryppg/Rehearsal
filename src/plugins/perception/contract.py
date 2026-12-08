"""Non-authoritative provider boundary for the frozen A02 wire contracts."""

from dataclasses import dataclass
from math import isfinite

from ...packages.contracts import validator


@dataclass(frozen=True)
class Basis:
    session_id: str
    plan_rev: str
    state_rev: int
    source_id: str
    epoch: int

    @classmethod
    def capture(cls, ctx, source_id, epoch):
        state = ctx["snapshot"]
        return cls(state["session_id"], state["plan_rev"], state["state_rev"], source_id, epoch)


def eligible(chunk, ctx, basis):
    if not validator("TranscriptChunk").is_valid(chunk) or chunk["kind"] != "final":
        return False
    state = ctx["snapshot"]
    return (
        basis == Basis.capture(ctx, chunk["source_id"], chunk["epoch"])
        and state["phase"] == "RUNNING"
        and ctx["plan"]["status"] == "FROZEN"
        and ctx["plan"]["id"] == basis.plan_rev
        and 0 < chunk["active_speech_ms"] <= chunk["end_ms"] - chunk["start_ms"]
        and bool(chunk["text"].strip())
    )


def inferred_basis(chunk, ctx):
    """Two-argument adapter only trusts a current final already present in context."""
    if not isinstance(chunk, dict):
        return None
    same_source = [item for item in ctx["recent_chunks"] if item["source_id"] == chunk.get("source_id")]
    latest = max(same_source, key=lambda item: (item["epoch"], item["end_ms"]), default=None)
    return Basis.capture(ctx, chunk["source_id"], chunk["epoch"]) if latest == chunk else None


def previous_final(chunk, ctx):
    """Caller supplies only same-basis history and clears it across gaps/locks."""
    return max((item for item in ctx["recent_chunks"]
                if item["kind"] == "final" and item["chunk_id"] != chunk["chunk_id"]
                and item["source_id"] == chunk["source_id"] and item["epoch"] == chunk["epoch"]
                and item["end_ms"] <= chunk["start_ms"]
                and chunk["end_ms"] - item["start_ms"] <= 10000
                and (item["confidence"] is None or item["confidence"] >= .5)),
               key=lambda item: (item["end_ms"], item["chunk_id"]), default=None)


def observation(provider, kind, basis, chunk, candidate, score, margin, reason, *, status=None, prior=None):
    evidence = [chunk["chunk_id"]]
    if prior is not None:
        evidence.insert(0, prior["chunk_id"])
    return {
        "provider_id": provider, "kind": kind, "basis_state_rev": basis.state_rev,
        "plan_rev": basis.plan_rev, "epoch": basis.epoch, "chunk_id": chunk["chunk_id"],
        "candidate_id": candidate, "score": score, "margin": margin,
        "evidence_chunk_ids": evidence, "reason": reason, "coverage_status": status,
    }


def filter_observations(observations, chunk, ctx, *, sent, current, providers):
    """Screen at dispatch/return. Core still owns authorization and every state change."""
    if sent != current or not eligible(chunk, ctx, current):
        return []
    plan, state = ctx["plan"], ctx["snapshot"]
    members = {member["id"] for member in plan["members"]}
    segments = {segment["id"]: segment for segment in plan["segments"]}
    cursor = segments.get(state["cursor"], {})
    selected = next((variant for variant in cursor.get("variants", ())
                     if variant["id"] == state["selected_variants"].get(state["cursor"])
                     and variant["status"] == "APPROVED"), None)
    claims = set() if selected is None else {block["claim_id"] for block in selected["blocks"]} - {None}
    evidence = {chunk["chunk_id"]}
    prior = previous_final(chunk, ctx)
    if prior is not None:
        evidence.add(prior["chunk_id"])
    known = {"ALIGNMENT": segments, "IDENTITY": members, "COVERAGE": claims}
    result = []
    seen = set()
    for item in observations:
        if (not validator("Observation").is_valid(item) or item["provider_id"] not in providers
                or not isfinite(item["score"]) or not isfinite(item["margin"])):
            continue
        kind, candidate = item["kind"], item["candidate_id"]
        ids = item["evidence_chunk_ids"]
        if (item["basis_state_rev"], item["plan_rev"], item["epoch"], item["chunk_id"]) != (
            current.state_rev, current.plan_rev, current.epoch, chunk["chunk_id"],
        ) or chunk["chunk_id"] not in ids or len(set(ids)) != len(ids) or not set(ids) <= evidence:
            continue
        if candidate is not None and candidate not in known[kind]:
            continue
        status = item["coverage_status"]
        if kind == "COVERAGE":
            if candidate is None or status not in {"PARTIAL", "UNCERTAIN", "COVERED"}:
                continue
            if status == "COVERED" and (state["identity_state"] != "ACTIVE" or state["track_state"] not in {
                "TRACKING", "RECOVER",
            } or cursor.get("speaker_id") != state["active_speaker"] or item["score"] < .85):
                continue
        elif status is not None or candidate is not None and (item["score"] < .60 or item["margin"] < .12):
            continue
        strong = candidate is not None and (kind != "COVERAGE" or status == "COVERED")
        if strong and chunk["confidence"] is not None and chunk["confidence"] < .5:
            continue
        key = kind, candidate if kind == "COVERAGE" else None
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result
