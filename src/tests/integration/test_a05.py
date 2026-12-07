import json
from pathlib import Path

from fastapi.testclient import TestClient

from rehearsal.main import create_app
from src.packages.contracts import validate

SECRET = "integration-test-only-0123456789abcdef"
PLAN = Path(__file__).resolve().parents[1] / "fixtures/session_simulation.json"


def make_room(client, monkeypatch):
    monkeypatch.setenv("HOST_SECRET", SECRET)
    auth = client.post("/api/v1/auth/host", json={"secret": SECRET}).json()
    assert set(auth) == {"token", "expires_at"}
    access = {**auth, "actor_id": "host"}
    host = {"Authorization": "Bearer " + access["token"]}
    project = client.post("/api/v1/projects", json={"title": "Practice"}, headers=host).json()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))["plan"]
    api = f'/api/v1/projects/{project["id"]}/plans'
    plan = client.post(api, json={**plan, "status": "DRAFT"}, headers=host).json()
    api = f'/api/v1/plans/{plan["id"]}'
    choices = [seg["variants"][0]["id"] for seg in plan["segments"]]
    assert client.post(api + "/review", json={"variant_ids": choices}, headers=host).is_success
    assert client.post(api + "/freeze", json={"revision": 1}, headers=host).is_success
    state = client.post("/api/v1/sessions", headers=host, json={
        "plan_rev": plan["id"], "mode": "REHEARSAL", "source": "SIMULATION", "record_audio": False,
    }).json()
    return access, host, state, '/api/v1/sessions/' + state["session_id"]


def invite(client, path, host, role, member=None):
    code = client.post(path + "/invites", headers=host, json={"role": role, "member_id": member}).json()
    credentials = client.post(path + "/join", json={"code": code["code"]})
    assert credentials.status_code == 200
    assert client.post(path + "/join", json={"code": code["code"]}).status_code == 401
    return credentials.json()


def auth_ws(socket, token, seq=None):
    socket.send_json({"kind": "auth", "token": token, "last_seq": seq})
    message = socket.receive_json()
    assert message["kind"] == "snapshot"
    return message["view"]


def test_control_stream_roles_reconnect_and_duplicate_commands(tmp_path, monkeypatch):
    with TestClient(create_app(data_path=tmp_path / "data.sqlite")) as client:
        access, host, state, path = make_room(client, monkeypatch)
        display = invite(client, path, host, "DISPLAY")
        member = invite(client, path, host, "MEMBER", "b")
        cmd = {"command_id": "begin", "session_id": state["session_id"], "actor_id": access["actor_id"],
               "expected_state_rev": state["state_rev"], "action": "session.start",
               "payload": {"speaker_id": "a", "segment_id": "s1"}}
        with client.websocket_connect(path + "/ws") as public, client.websocket_connect(path + "/ws") as private:
            initial = auth_ws(public, display["token"])
            validate("PublicView", initial)
            mine = auth_ws(private, member["token"])
            validate("MemberView", mine)
            assert {seg["speaker_id"] for seg in mine["own_segments"]} == {"b"}
            forbidden = {**cmd, "actor_id": member["actor_id"]}
            assert client.post(path + "/commands", json=forbidden,
                               headers={"Authorization": "Bearer " + member["token"]}).status_code == 403
            first = client.post(path + "/commands", json=cmd, headers=host).json()
            assert first["ok"] and client.post(path + "/commands", json=cmd, headers=host).json() == first
            visible = public.receive_json()
            validate("RoleEvent", visible)
            assert visible["seq"] == initial["seq"] + 1
            assert visible["view"]["phase"] == "RUNNING"
            assert private.receive_json()["view"]["cursor"] is None
        with client.websocket_connect(path + "/ws") as public:
            snapshot = auth_ws(public, display["token"], seq=0)
            assert snapshot["seq"] == visible["seq"]
            public.send_json({"kind": "ping"})
            assert public.receive_json()["kind"] == "pong"
        assert client.get(path + "/snapshot", headers={"Origin": "https://invalid.example", **host}).status_code == 403
