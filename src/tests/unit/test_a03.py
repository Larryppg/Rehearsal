from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest

from src.packages.contracts import ContractError, validate

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/packages/session-core"))
from rehearsal_core import Principal, Transition, advance, authorize, check_revision, initialize, manual, replay


@pytest.fixture
def fixture():
    return json.loads((ROOT / "src/tests/fixtures/session_simulation.json").read_text(encoding="utf-8"))


def test_fixture_replays_and_rejects_a_gap(fixture):
    assert replay(fixture["events"]) == fixture["expected_snapshot"]
    with pytest.raises(ValueError, match="sequence"):
        replay(fixture["events"][:2] + fixture["events"][3:])


def test_manual_clock_pause_and_review(fixture):
    plan = fixture["plan"]
    host = Principal("host", "HOST")
    initial = initialize("room", plan, "REHEARSAL", "REAL", host.actor_id)
    state = replay([initial])
    events = [initial]
    assert not state["audio_consent"]

    def invoke(action, payload):
        nonlocal state
        command = validate("Command", {
            "command_id": f"cmd-{len(events)}", "session_id": state["session_id"],
            "actor_id": host.actor_id, "expected_state_rev": state["state_rev"],
            "action": action, "payload": payload,
        })
        authorize(command, state, host)
        check_revision(command, state)
        transition = Transition(state, host.actor_id)
        manual(transition, plan, command, host)
        events.extend(transition.events)
        state = transition.state

    invoke("session.start", {"speaker_id": "a", "segment_id": "s1"})
    state = advance(state, 3000)
    invoke("coverage.set", {"claim_id": "c1", "status": "COVERED", "reason": "Reviewed"})
    invoke("session.pause", {})
    assert advance(state, 4000) == state
    invoke("session.resume", {})
    invoke("cursor.set", {"segment_id": "s3", "reason": "Moved ahead"})
    assert state["coverage"]["c5"]["status"] == "UNSEEN"
    invoke("cursor.set", {"segment_id": "s1", "reason": "Back to first point"})
    assert state["coverage"]["c1"]["status"] == "COVERED"
    invoke("speaker.set", {"speaker_id": "b", "reason": "Handed off"})
    state = advance(state, 321)
    invoke("session.end", {})
    assert state["used_ms"] == {"a": 3000, "b": 321, "c": 0, "d": 0}
    assert state["elapsed_ms"] == 3321
    assert state["started_segments"] == ["s1", "s3"]
    assert state == replay(events)


def test_member_cannot_start_and_stale_host_is_rejected(fixture):
    state = fixture["expected_snapshot"]
    command = deepcopy(fixture["commands"][0])
    with pytest.raises(ContractError) as failure:
        authorize(command, state, Principal("host", "MEMBER", "a"))
    assert failure.value.code == "FORBIDDEN"
    with pytest.raises(ContractError) as failure:
        check_revision(command, state)
    assert failure.value.code == "REV_CONFLICT"
