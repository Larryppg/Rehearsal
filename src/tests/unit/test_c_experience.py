"""C03/C04/C13 read-only checks against the shared v1 contract and reducer."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from rehearsal.projection import view_for
from rehearsal_core import Principal, replay
from src.packages.contracts import validate
from src.plugins.experience import (
    DEFAULT_FLAGS, EnhancementRegistry, build_timeline, compare_replays, nearest_entry,
)


def load(name):
    path = Path(__file__).parents[1] / "fixtures" / "c" / (name + ".json")
    return json.loads(path.read_text(encoding="utf-8"))


def by_id(result, key):
    return next(row for row in result["rows"] if row["second_claim_id"] == key)


@pytest.mark.parametrize("name", ["replay_bundle", "replay_round1", "replay_round2", "replay_unmapped"])
def test_replay_fixture_is_a_finished_simulated_session(name):
    bundle = validate("ReplayBundle", load(name))
    state = replay(bundle["events"])
    assert state["source"] == bundle["source"] == "SIMULATION"
    assert state["plan_rev"] == bundle["plan"]["id"]
    assert state["phase"] == "ENDED"
    assert sum(state["used_ms"].values()) == state["elapsed_ms"]
    assert set(state["coverage"]) == {claim["id"] for claim in bundle["plan"]["claims"]}


def test_member_fixture_matches_server_projection():
    bundle = load("replay_round1")
    view = validate("MemberView", load("member_view"))
    state = replay(bundle["events"][:view["seq"]])
    assert view == view_for(state, bundle["plan"], Principal("member-a", "MEMBER", "a"))
    assert all(item["reason"] == "" for item in view["own_coverage"].values())


def test_timeline_tracks_focus_and_order_are_deterministic():
    bundle = load("replay_bundle")
    events = bundle["events"]
    events[0]["event_id"], events[1]["event_id"] = "z", "a"
    events.reverse()
    original = deepcopy(bundle)
    timeline = build_timeline(bundle)
    assert bundle == original
    assert timeline["lanes"] == [
        "phase", "speaker", "speech", "coverage", "slide", "eta", "intervention", "gap", "media",
    ]
    assert {e["lane"] for e in timeline["entries"]} == set(timeline["lanes"]) - {"media"}
    assert [e["seq"] for e in timeline["entries"][:2]] == [1, 2]
    assert nearest_entry(timeline, 1010, "speech")["t_ms"] == 1000
    assert nearest_entry(timeline, 0, "slide")["slide_id"] == "p1"
    assert nearest_entry(timeline, 0, "eta")["estimates"][0]["confidence"] == "LOW"
    assert nearest_entry(timeline, 0, "media") is None
    assert "The system keeps" not in json.dumps(timeline)


def test_missing_and_redacted_audio_do_not_disable_event_navigation():
    bundle = load("replay_round2")
    timeline = build_timeline(bundle)
    assert timeline["simulation"] and timeline["media_status"] == "missing_or_unavailable"
    selected = nearest_entry(timeline, 7900, "coverage")
    assert selected["evidence_refs"] == ["chunk2", "ev6"]
    media = bundle["media"][0]
    media.update(available=True, asset_ref="private-path")
    available = build_timeline(bundle)
    assert available["media_status"] == "available"
    assert nearest_entry(available, 4500, "media")["media_id"] == media["id"]
    bundle["redacted"] = True
    event = dict(bundle["events"][-1], type="privacy.redacted", event_id="remove",
                 seq=len(bundle["events"]) + 1, payload={"media_ids": [media["id"]], "reason": "removed"})
    bundle["events"].append(event)
    timeline = build_timeline(bundle)
    assert timeline["redacted"] and not timeline["media"][0]["available"]
    assert timeline["media_status"] == "missing_or_unavailable"
    assert "private-path" not in json.dumps(timeline)
    bundle["media"].append(dict(media, id="new"))
    assert build_timeline(bundle)["media_status"] == "available"


def test_bad_event_identity_is_rejected():
    first = load("replay_round1")
    second = load("replay_round2")
    for field, value in (("seq", 1), ("event_id", "ev1"), ("source", "REAL"), ("state_rev", 10),
                         ("session_id", "other"), ("plan_rev", "other")):
        invalid = deepcopy(second)
        invalid["events"][1][field] = value
        with pytest.raises(ValueError):
            build_timeline(invalid)
        with pytest.raises(ValueError):
            compare_replays(first, invalid)


def test_partial_or_duplicate_chunks_are_not_claim_evidence():
    first, second = load("replay_round1"), load("replay_round2")
    chunk = next(e["payload"]["chunk"] for e in second["events"] if e["type"] == "speech.final")
    chunk["kind"] = "partial"
    with pytest.raises(ValueError):
        compare_replays(first, second)
    chunk.update(kind="final", chunk_id="chunk2")
    with pytest.raises(ValueError):
        build_timeline(second)


def test_recovery_and_speaker_requests_have_distinct_tracks():
    bundle = load("replay_round1")
    end = bundle["events"].pop()
    bundle["events"].extend([
        dict(end, type="speaker.requested", event_id="request", state_rev=end["state_rev"] - 1,
             payload={"speaker_id": "b", "reason": "SIMULATION"}),
        dict(end, type="session.recovered", seq=end["seq"] + 1, event_id="recover",
             payload={"phase": "PAUSED", "reason": "SIMULATION"}),
    ])
    validate("ReplayBundle", bundle)
    timeline = build_timeline(bundle)
    assert nearest_entry(timeline, 4000, "speaker")["requested_speaker"] == "b"
    assert nearest_entry(timeline, 4000, "gap")["event_id"] == "recover"


def test_real_repeat_and_missing_duration():
    first, second = load("replay_round1"), load("replay_round2")
    original = deepcopy(second)
    result = compare_replays(first, second)
    assert second == original
    assert result["source"] == "SIMULATION" and result["unknown_count"] == 0
    c1, c2 = by_id(result, "c1"), by_id(result, "c2")
    assert c1["classification"] == "repeated"
    assert (c1["first_repeat_count"], c1["second_repeat_count"]) == (0, 1)
    assert c1["second_evidence"] == ["chunk1", "chunk3"]
    assert c2["classification"] == "improved"
    assert c2["first_duration_ms"] is c2["delta_ms"] is None
    assert c2["second_duration_ms"] == 3500
    assert c2["second_evidence"] == ["chunk2"]


@pytest.mark.parametrize("prior,status,ids", [
    ("COVERED", "COVERED", ["chunk1"]),
    ("COVERED", "COVERED", ["chunk1", "chunk1"]),
    ("COVERED", "COVERED", ["missing"]),
    ("COVERED", "UNSEEN", []),
    ("COVERED", "UNCERTAIN", ["chunk3"]),
    ("PARTIAL", "COVERED", ["chunk1", "chunk3"]),
])
def test_corrections_and_reused_evidence_are_not_repeats(prior, status, ids):
    first, second = load("replay_round1"), load("replay_round2")
    past, final = [e["payload"]["record"] for e in second["events"]
                   if e["type"] == "coverage.changed" and e["payload"]["claim_id"] == "c1"]
    past["status"] = prior
    final.update(status=status, evidence_chunk_ids=ids)
    row = by_id(compare_replays(first, second), "c1")
    assert row["second_repeat_count"] == 0
    if status == "UNSEEN":
        assert row["classification"] == "missing"
    if status == "UNCERTAIN":
        assert row["classification"] == "unknown"
    if not ids or "missing" in ids:
        assert row["second_duration_ms"] is row["delta_ms"] is None


def test_duration_is_interval_union_and_speed_is_not_quality():
    first, second = load("replay_round1"), load("replay_round2")
    chunk = next(e["payload"]["chunk"] for e in second["events"]
                 if e["type"] == "speech.final" and e["payload"]["chunk"]["chunk_id"] == "chunk3")
    chunk.update(start_ms=3200, end_ms=4400, active_speech_ms=1200)
    row = by_id(compare_replays(first, second), "c1")
    assert (row["first_duration_ms"], row["second_duration_ms"], row["delta_ms"]) == (3000, 3400, 400)
    shorter = deepcopy(first)
    next(e for e in shorter["events"] if e["type"] == "speech.final")["payload"]["chunk"]["start_ms"] = 1900
    row = by_id(compare_replays(first, shorter), "c1")
    assert row["delta_ms"] == -900 and row["classification"] == "unchanged"


def test_unmapped_ids_are_preserved_on_both_sides_and_explicit_mapping_wins():
    first, second = load("replay_round1"), load("replay_unmapped")
    result = compare_replays(first, second)
    assert by_id(result, "c7")["classification"] == "unknown"
    assert by_id(result, None)["first_claim_id"] == "c2"
    assert result["unknown_count"] == 2
    mapped = compare_replays(first, second, {"c7": "c2"})
    assert mapped["unknown_count"] == 0
    assert by_id(mapped, "c7")["classification"] == "improved"
    reserved = compare_replays(first, second, {"c7": "c1"})
    assert by_id(reserved, "c7")["first_claim_id"] == "c1"
    assert by_id(reserved, "c1")["classification"] == "unknown"
    second["plan"]["claims"][0]["text"] = "A different argument"
    assert by_id(compare_replays(first, second), "c1")["classification"] == "unknown"
    assert by_id(compare_replays(first, second, {"c1": "c1"}), "c1")["classification"] == "repeated"


def test_unrelated_projects_and_invalid_mappings_are_rejected():
    first, second = load("replay_round1"), load("replay_round2")
    for mapping in ({"c1": "c2", "c3": "c2"}, {"ghost": "c2"}, {"c2": "ghost"}):
        with pytest.raises(ValueError):
            compare_replays(first, second, mapping)
    second["plan"]["project_id"] = "other"
    with pytest.raises(ValueError):
        compare_replays(first, second, {"c1": "c1"})


def test_unseen_optional_claim_is_not_labeled_as_a_missing_mandatory_claim():
    result = compare_replays(load("replay_round2"), load("replay_round1"))
    row = by_id(result, "c2")
    assert not row["second_mandatory"] and row["classification"] == "regressed"
    assert result["totals"]["missing"] == 0


def test_flags_fail_closed_and_do_not_surface_error_details():
    name, other, third = DEFAULT_FLAGS
    assert not any(DEFAULT_FLAGS.values())
    registry = EnhancementRegistry({name: True, other: "false", "unexpected": True})
    assert registry.enabled(name) and not registry.enabled(other)
    assert not registry.enabled("unexpected") and not registry.enabled(third)
    registry.record_failure(name, "private exception body")
    registry.record_failure("unexpected", "private exception body")
    model = registry.view_model()
    assert model["baseline_available"] and model["states"][name] == "FALLBACK"
    assert not registry.enabled(name)
    assert "unexpected" not in str(model) and "private" not in str(registry)
