from fastapi.testclient import TestClient

from rehearsal.main import create_app
from rehearsal.media import Recording
from test_a05 import invite, make_room


def test_consent_precedes_audio_and_media_deletion_is_scoped(tmp_path, monkeypatch):
    app = create_app(data_path=tmp_path / "data.sqlite")
    with TestClient(app) as client:
        access, host, state, path = make_room(client, monkeypatch)
        display = invite(client, path, host, "DISPLAY")
        public = {"Authorization": "Bearer " + display["token"]}
        room = state["session_id"]
        with client.websocket_connect(path + "/audio") as stream:
            stream.send_json({"kind": "auth", "token": access["token"], "last_seq": None})
            assert stream.receive_json()["code"] == "FORBIDDEN"
        assert not (tmp_path / "recordings").is_dir()
        assert client.request("DELETE", path + "/media", headers=host, json={"confirmed": False}).status_code == 422
        assert client.request("DELETE", path + "/media", headers=public, json={"confirmed": True}).status_code == 403
        # Pre-existing synthetic media exercises the deletion path without a microphone.
        recording = Recording(tmp_path / "recordings", room, 0)
        recording.append(bytes(3200), 100)
        app.state.rooms.repo.db.execute("PRAGMA busy_timeout = 500")
        recording.finish(app.state.rooms.repo, room)
        assert client.get(path + "/media/" + recording.id, headers=public).status_code == 403
        assert client.get(path + "/media/" + recording.id, headers=host).status_code == 200
        revoked = client.request("DELETE", path + "/media", headers=host, json={"confirmed": True})
        assert revoked.json() == {"deleted": [recording.id]}
        assert not recording.final.exists()
        assert client.get(path + "/media/" + recording.id, headers=host).status_code == 404
        assert app.state.rooms.repo.events(room)[-1]["type"] == "privacy.redacted"
