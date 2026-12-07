import json
from pathlib import Path

from fastapi.testclient import TestClient

from rehearsal.main import create_app

ROOT = Path(__file__).resolve().parents[3]
SECRET = "plan-test-only-0123456789abcdef0123456789"


def test_authenticated_review_freeze_new_revision_and_room(tmp_path, monkeypatch):
    monkeypatch.setenv("HOST_SECRET", SECRET)
    plan = json.loads((ROOT / "src/tests/fixtures/session_simulation.json").read_text())["plan"]
    plan["status"] = "DRAFT"
    with TestClient(create_app(data_path=tmp_path / "database.sqlite")) as client:
        assert client.get("/api/v1/projects").status_code == 401
        token = client.post("/api/v1/auth/host", json={"secret": SECRET}).json()["token"]
        client.headers["Authorization"] = f"Bearer {token}"
        project = client.post("/api/v1/projects", json={"title": "Practice"}).json()
        url = f"/api/v1/projects/{project['id']}/plans"
        draft = client.post(url, json=plan).json()
        draft_url = f"/api/v1/plans/{draft['id']}"
        assert draft["revision"] == 1
        assert client.post(draft_url + "/freeze", json={"revision": 1}).status_code == 422
        variant_ids = [item["variants"][0]["id"] for item in draft["segments"]]
        reviewed = client.post(draft_url + "/review", json={"variant_ids": variant_ids}).json()
        assert reviewed["status"] == "REVIEW"
        frozen = client.post(draft_url + "/freeze", json={"revision": 1}).json()
        assert frozen["status"] == "FROZEN"
        assert client.patch(draft_url, json=draft).status_code == 409
        assert client.post(url, json=draft).json()["revision"] == 2
        assert client.get(draft_url).json() == frozen
        state = client.post("/api/v1/sessions", json={
            "plan_rev": draft["id"], "mode": "REHEARSAL", "source": "REAL", "record_audio": True,
        }).json()
        assert state["phase"] == "READY" and not state["audio_consent"] and not state["record_audio"]
