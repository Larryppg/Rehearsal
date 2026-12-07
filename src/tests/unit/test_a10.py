from copy import deepcopy
import json
from pathlib import Path

from rehearsal.rooms import Rooms
from rehearsal_core import Transition
from rehearsal_perception import Perception, claim_status, edit_distance, pattern_mask, tokens

BASE = Path(__file__).resolve().parents[1] / "fixtures/session_simulation.json"


def fixture():
    return json.loads(BASE.read_text(encoding="utf-8"))


def final(text, *, key="speech", epoch=1, active=2700):
    return {"chunk_id": key, "source_id": "test", "epoch": epoch, "start_ms": 0, "end_ms": 3000,
            "text": text, "language": "en", "kind": "final", "confidence": None, "active_speech_ms": active}


def test_candidate_matching_keeps_cursor_and_coverage_separate():
    data = fixture()
    state = deepcopy(data["expected_snapshot"])
    state["track_state"] = "TRACKING"
    state["coverage"]["c1"].update(status="UNSEEN", evidence_chunk_ids=[])
    start = data["plan"]["segments"][0]["variants"][0]["blocks"][0]["text"]
    change = Transition(state)
    Perception().observe(change, data["plan"], final(start))
    assert change.state["cursor"] == "s1"
    assert change.state["coverage"]["c1"]["status"] == "COVERED"
    assert change.state["coverage"]["c5"]["status"] == "UNSEEN"


def test_numbers_and_negation_do_not_add_coverage():
    claim = {"critical_tokens": ["15"]}
    block = {"text": "We reduced the project costs by 15 percent"}
    assert claim_status(block, claim, tokens(block["text"])) == "COVERED"
    assert claim_status(block, claim, tokens("We reduced the project costs by 50 percent")) != "COVERED"
    assert claim_status(block, claim, tokens("We did not reduce the project costs by 15 percent")) != "COVERED"
    assert edit_distance(3, pattern_mask(tuple("abc")), tuple("abd")) == 1
