from copy import deepcopy

from rehearsal.rooms import Principal, Rooms
from rehearsal.security import member_actor
from rehearsal.storage import Repository
from rehearsal_compiler import count_units
from test_a05 import PLAN
import json


def test_compression_waits_for_members_and_expires_atomically(tmp_path):
    template = json.loads(PLAN.read_text(encoding="utf-8"))["plan"]
    plan = deepcopy(template)
    plan["total_ms"] = 34000
    plan["members"] = plan["members"][:2]
    plan["segments"] = plan["segments"][:2]
    plan["claims"] = [claim for claim in plan["claims"] if claim["id"] in {"c1", "c3", "c4"}]
    plan["segments"][0]["claim_ids"] = ["c1"]
    plan["segments"][0]["variants"] = [plan["segments"][0]["variants"][0]]
    plan["segments"][0]["variants"][0]["blocks"] = [
        block for block in plan["segments"][0]["variants"][0]["blocks"] if block["claim_id"] == "c1"
    ]
    bfull, bshort = plan["segments"][1]["variants"][:2]
    for block in bfull["blocks"]:
        if block["claim_id"] == "c4":
            block["text"] = " ".join(["optional example with supporting context and other details"] * 7)
            block["units"] = count_units(block["text"])
    for member in plan["members"]:
        member["target_ms"] = 17000
        member["min_ms"] = 0

    repo = Repository(tmp_path / "rooms.sqlite")
    try:
        repo.insert_project({"id": plan["project_id"], "title": "Synthetic"})
        repo.insert_plan(plan)
        time = [0]
        rooms = Rooms(repo, clock_ms=lambda: time[0])
        host = Principal("host", "HOST")
        member = Principal(member_actor("b"), "MEMBER", "b")
        state = rooms.create(plan, {"mode": "REHEARSAL", "source": "SIMULATION"}, host)
        room = state["session_id"]

        def send(action, payload, number, actor=host, rev=None):
            return rooms.command({
                "action": action, "payload": payload, "command_id": str(number),
                "session_id": room, "actor_id": actor.actor_id,
                "expected_state_rev": rooms.snapshot(room)["state_rev"] if rev is None else rev,
            }, actor)

        assert send("session.start", {"speaker_id": "a", "segment_id": "s1"}, 1)["ok"]
        assert send("audio.consent", {"allowed": True, "record_audio": False}, 2)["ok"]
        time[0] = 14000
        rooms.observe(room, lambda tx: tx.emit("asr.changed", asr_state="STREAMING", reason="synthetic test"))
        rooms.speech(room, {
            "chunk_id": "fixture-1", "source_id": "test", "epoch": 1, "start_ms": 0, "end_ms": 13000,
            "language": "en", "kind": "final", "confidence": None, "active_speech_ms": 12000,
            "text": " ".join(["one two three four five six seven eight"] * 3),
        })
        assert send("coverage.set", {"claim_id": "c1", "status": "COVERED", "reason": "manual synthetic test"}, 3)["ok"]
        proposed = send("schedule.request", {}, 4)
        assert proposed["ok"], proposed
        pending = rooms.snapshot(room)["proposal"]
        assert pending["selected_variants"]["s2"] == bshort["id"]
        assert pending["status"] == "PENDING"
        assert pending["affected_member_ids"] == ["b"]
        payload = {"proposal_id": pending["id"]}
        assert send("proposal.approve", payload, 5)["ok"]
        assert rooms.snapshot(room)["selected_variants"]["s2"] == bfull["id"]
        expired = send("proposal.approve", payload, 6, member, rev=0)
        assert expired["code"] == "REV_CONFLICT"
        result = send("proposal.approve", payload, 7, member)
        assert result["ok"], result
        applied = rooms.snapshot(room)
        assert applied["proposal"]["status"] == "APPLIED"
        assert applied["selected_variants"]["s2"] == bshort["id"]
        assert sum(event["type"] == "schedule.applied" for event in repo.events(room)) == 1
        assert send("proposal.create", {
            "kind": "MANUAL_BUDGET", "selected_variants": applied["selected_variants"],
            "budget_ms": {"a": 18000, "b": 16000}, "reserve_ms": 0, "reason": "expiry test",
        }, 8)["ok"]
        waiting = rooms.snapshot(room)["proposal"]
        time[0] = waiting["expires_ms"]
        rejected = send("proposal.approve", {"proposal_id": waiting["id"]}, 9, member)
        assert rejected["code"] == "PROPOSAL_EXPIRED"
        assert rooms.snapshot(room)["budget_ms"] == applied["budget_ms"]
    finally:
        repo.close()
