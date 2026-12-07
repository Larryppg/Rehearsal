import json
from pathlib import Path
import sqlite3
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/packages/session-core"))
from rehearsal_core import Principal, replay
from rehearsal.rooms import Rooms
from rehearsal.storage import Repository


@pytest.fixture
def room_setup(tmp_path):
    plan = json.loads((ROOT / "src/tests/fixtures/session_simulation.json").read_text())["plan"]
    path = tmp_path / "session.sqlite"
    repo = Repository(path)
    repo.insert_project({"id": plan["project_id"], "title": "Fixture"})
    repo.insert_plan(plan)
    timing = [0]
    rooms = Rooms(repo, clock_ms=lambda: timing[0])
    host = Principal("host", "HOST")
    state = rooms.create(plan, {"mode": "REHEARSAL", "source": "SIMULATION"}, host)
    command = {
        "command_id": "start", "expected_state_rev": 0, "session_id": state["session_id"],
        "actor_id": host.actor_id, "action": "session.start",
        "payload": {"speaker_id": "a", "segment_id": "s1"},
    }
    yield path, repo, rooms, timing, host, command
    repo.close()


def test_idempotence_checkpoint_and_recovery(room_setup):
    path, repo, rooms, timing, host, command = room_setup
    room = command["session_id"]
    started = rooms.command(command, host)
    assert started["ok"]
    timing[0] = 1500
    rooms.checkpoint()
    assert rooms.command(command, host) == started
    assert rooms.command({**command, "expected_state_rev": 1}, host)["code"] == "DUPLICATE_CONFLICT"
    timing[0] = 5000
    with_second_process = Repository(path)
    try:
        restored = Rooms(with_second_process, clock_ms=lambda: timing[0])
        restored.recover()
        assert restored.snapshot(room)["phase"] == "PAUSED"
        assert restored.snapshot(room)["elapsed_ms"] == 1500
        assert restored.snapshot(room) == replay(with_second_process.events(room))
        assert with_second_process.events(room)[-1]["type"] == "audio.gap"
        assert restored.command(command, host) == started
    finally:
        with_second_process.close()


def test_failed_commit_leaves_no_new_state_or_ack(room_setup):
    _, repo, rooms, _, host, command = room_setup
    room = command["session_id"]
    repo.db.execute("""
        CREATE TRIGGER fail_command BEFORE INSERT ON commands
        BEGIN SELECT RAISE(ABORT, 'test failure'); END
    """)
    with pytest.raises(sqlite3.IntegrityError):
        rooms.command(command, host)
    assert len(repo.events(room)) == 1
    assert repo.snapshot(room)["phase"] == "READY"
    assert repo.previous_command(room, "start") is None
    repo.db.execute("DROP TRIGGER fail_command")
    assert rooms.command(command, host)["ok"]
