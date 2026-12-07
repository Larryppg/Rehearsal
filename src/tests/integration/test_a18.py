from fastapi.testclient import TestClient

from rehearsal.main import create_app
from rehearsal_core import replay
from src.packages.contracts import validate
from test_a05 import invite, make_room


def test_export_keeps_order_and_excludes_private_content(tmp_path, monkeypatch):
    with TestClient(create_app(data_path=tmp_path / "data.sqlite")) as client:
        access, host, state, path = make_room(client, monkeypatch)
        display = invite(client, path, host, "DISPLAY")
        role = {"Authorization": "Bearer " + display["token"]}
        assert client.get(path + "/replay", headers=role).status_code == 403
        assert client.get(path + "/replay", headers=host).status_code == 409

        def send(action, payload):
            snapshot = client.get(path + "/snapshot", headers=host).json()
            return client.post(path + "/commands", headers=host, json={
                "command_id": action, "session_id": state["session_id"], "actor_id": access["actor_id"],
                "expected_state_rev": snapshot["state_rev"], "action": action, "payload": payload,
            })

        assert send("session.start", {"speaker_id": "a", "segment_id": "s1"}).is_success
        assert send("coverage.set", {"claim_id": "c1", "status": "COVERED", "reason": "private-test-note"}).is_success
        assert send("session.end", {}).is_success
        full = validate("ReplayBundle", client.get(path + "/replay", headers=host).json())
        assert replay(full["events"]) == client.get(path + "/snapshot", headers=host).json()
        assert full["media"] == []
        report = client.get(path + "/replay?format=redacted", headers=host).json()
        assert report["source"] == "SIMULATION" and report["redacted"]
        assert report["mandatory_covered"] == 1
        assert all(set(event) == {"type", "t_session_ms", "seq"} for event in report["timeline"])
        text = client.get(path + "/replay?format=text", headers=host).text
        assert "private-test-note" not in text
