import json
from pathlib import Path

import pytest

from rehearsal.rooms import Rooms
from rehearsal_schedule import Option, rounded, search

CASES = json.loads((Path(__file__).resolve().parents[1] / "fixtures/scheduler_cases.json")
                   .read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_documented_optimizer_vectors(case):
    data, expected = case["input"], case["expected"]
    required, covered = set(data["required_claims"]), set(data["covered_claims"])
    rows = []
    allowed = covered | required
    for segment in data["segments"]:
        known = set().union(*(set(variant["claim_ids"]) for variant in segment["variants"]))
        allowed |= known
        rows.append([
            Option(segment["id"], segment["speaker_id"], variant["id"], tuple(variant["claim_ids"]),
                   rounded(variant["duration_ms"]), variant["loss"])
            for variant in segment["variants"] if variant["approved"] and data["comfort_limit_ok"]
            and (segment["id"] not in data["started_segments"] or variant["id"] == data.get("locked_variant"))
            and (required & known) - covered <= set(variant["claim_ids"])
        ])
    kwargs = dict(total_ms=data["total_ms"], elapsed_ms=data["elapsed_ms"], used=data["used_ms"],
                  minimum=data["min_total_ms"], target=data["min_total_ms"],
                  baseline={segment["id"]: data.get("locked_variant", "full") for segment in data["segments"]},
                  required=required, covered=covered,
                  prerequisites={key: tuple(data["requires"].get(key, [])) for key in allowed},
                  limit=data.get("search_limit", 100000))
    if expected["status"] == "INVALID_INPUT":
        with pytest.raises(ValueError):
            search(rows, **kwargs)
        return
    found = search(rows, **kwargs)
    assert found.status == expected["status"]
    if found.candidate:
        assert [option.variant for option in found.candidate.options] == expected["selected"]
        assert sum(found.candidate.budget.values()) + found.candidate.reserve == data["total_ms"]
        if "min_alloc_b_ms" in expected:
            assert found.candidate.minimums["b"] == expected["min_alloc_b_ms"]
