from rehearsal_core import Transition
from rehearsal_perception import Perception

from test_a10 import final, fixture


def test_handoff_is_only_a_candidate_and_manual_lock_wins():
    bundle = fixture()
    state = bundle["expected_snapshot"]
    state["track_state"] = "TRACKING"
    members = bundle["plan"]["members"]
    member = members[1]
    speech = final("Next " + member["display_name"] + " will speak")
    observed = Transition(state)
    runtime = Perception()
    runtime.observe(observed, bundle["plan"], speech)
    assert observed.state["active_speaker"] == members[0]["id"]
    assert observed.state["identity_candidate"] == member["id"]
    assert observed.state["identity_state"] == "HANDOFF"

    locked = Transition(state)
    runtime = Perception(lock_until=state["elapsed_ms"] + 5000)
    runtime.observe(locked, bundle["plan"], speech)
    assert locked.state["identity_candidate"] is None
    assert locked.state["active_speaker"] == members[0]["id"]
