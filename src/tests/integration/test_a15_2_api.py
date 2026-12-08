from uuid import uuid4

from fastapi.testclient import TestClient

from rehearsal.main import create_app
from rehearsal_core import replay
from test_a05 import SECRET


def host_headers(client, monkeypatch):
    monkeypatch.setenv("HOST_SECRET", SECRET)
    token = client.post("/api/v1/auth/host", json={"secret": SECRET}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_quick_rehearsal_persists_a_replayable_start_and_reuses_retries(tmp_path, monkeypatch):
    app = create_app(data_path=tmp_path / "data.sqlite")
    endpoint = "/api/v1/sessions/quick"
    script = "  好的，开始。\n\nPart two.  "
    payload = {"script": script, "request_id": uuid4().hex}
    with TestClient(app) as client:
        assert client.post(endpoint, json=payload).status_code == 401
        headers = host_headers(client, monkeypatch)
        assert client.post(endpoint, json={**payload, "script": " \n "}, headers=headers).status_code == 422
        assert client.post(endpoint, json={**payload, "script": "a" * 20001}, headers=headers).status_code == 422
        response = client.post(endpoint, json=payload, headers=headers)
        assert response.status_code == 201
        session = response.json()
        assert session["phase"] == "RUNNING"
        assert session["source"] == "REAL"
        assert session["mode"] == "REHEARSAL"
        assert not session["audio_consent"] and not session["record_audio"]
        plan = client.get("/api/v1/plans/" + session["plan_rev"], headers=headers).json()
        assert plan["total_ms"] == 300_000
        assert (plan["status"], plan["revision"]) == ("FROZEN", 1)
        assert len(plan["members"]) == len(plan["segments"]) == 1
        assert session["active_speaker"] == plan["members"][0]["id"]
        assert session["cursor"] == plan["segments"][0]["id"]
        variant = plan["segments"][0]["variants"][0]
        assert variant["status"] == "APPROVED"
        assert variant["blocks"][0]["text"] == script
        assert variant["blocks"][0]["claim_id"] is None

        retried = client.post(endpoint, json=payload, headers=headers).json()
        assert retried["session_id"] == session["session_id"]
        changed = client.post(endpoint, json={**payload, "script": "另一段"}, headers=headers)
        assert changed.status_code == 409
        assert len(client.get("/api/v1/projects", headers=headers).json()) == 1
        assert len(client.get("/api/v1/sessions", headers=headers).json()) == 1
        log = app.state.rooms.repo.events(session["session_id"])
        assert [event["type"] for event in log[:2]] == ["session.created", "session.phase"]
        assert replay(log[:2]) == session


def test_quick_rehearsal_rolls_back_project_plan_and_room_on_failed_start(tmp_path, monkeypatch):
    def fail(*_args):
        raise RuntimeError("Injected failure while saving start command")

    app = create_app(data_path=tmp_path / "data.sqlite")
    with TestClient(app, raise_server_exceptions=False) as client:
        headers = host_headers(client, monkeypatch)
        monkeypatch.setattr(app.state.rooms.repo, "add_command", fail)
        response = client.post("/api/v1/sessions/quick", headers=headers, json={
            "script": "快速试讲事务验证", "request_id": uuid4().hex,
        })
        assert response.status_code == 500
        repo = app.state.rooms.repo
        assert repo.projects() == []
        assert repo.rooms() == []
        assert repo.db.execute("SELECT COUNT(*) FROM plans").fetchone()[0] == 0
        assert app.state.rooms.anchors == {}
