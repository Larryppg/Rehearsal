from fastapi.testclient import TestClient

from rehearsal.main import create_app
from test_a05 import make_room


def test_baseline_without_model_or_enhancements(tmp_path, monkeypatch):
    monkeypatch.setenv("ASR_PROVIDER", "none")
    for feature in ("SPEAKER_EMBEDDING", "SEMANTIC_ALIGNMENT", "REPLAY_STUDIO", "EXTENSIONS"):
        monkeypatch.setenv("ENABLE_" + feature, "false")
    with TestClient(create_app(data_path=tmp_path / "manual.sqlite")) as client:
        access, host, state, path = make_room(client, monkeypatch)
        assert client.get("/api/v1/health").json()["asr"] == "UNAVAILABLE"
        start = client.post(path + "/commands", headers=host, json={
            "command_id": "manual-start", "session_id": state["session_id"], "actor_id": access["actor_id"],
            "expected_state_rev": 0, "action": "session.start",
            "payload": {"segment_id": "s1", "speaker_id": "a"},
        })
        assert start.is_success
        view = client.get(path + "/snapshot", headers=host).json()
        assert view["phase"] == "RUNNING" and view["track_state"] == "MANUAL"


def test_model_start_failure_keeps_clock_and_manual_control(tmp_path, monkeypatch):
    def fail_before_capture(*args):
        raise OSError("synthetic model failure")

    app = create_app(data_path=tmp_path / "manual.sqlite")
    with TestClient(app) as client:
        access, host, first, path = make_room(client, monkeypatch)

        def send(action, payload):
            view = client.get(path + "/snapshot", headers=host).json()
            return client.post(path + "/commands", headers=host, json={
                "command_id": action, "session_id": first["session_id"], "actor_id": access["actor_id"],
                "expected_state_rev": view["state_rev"], "action": action, "payload": payload,
            })

        assert send("session.start", {"segment_id": "s1", "speaker_id": "a"}).is_success
        assert send("audio.consent", {"allowed": True, "record_audio": False}).is_success
        monkeypatch.setattr(app.state.audio, "healthy", lambda: True)
        monkeypatch.setattr(app.state.audio, "provider", fail_before_capture)
        with client.websocket_connect(path + "/audio") as audio:
            audio.send_json({"kind": "auth", "token": access["token"], "last_seq": None})
            epoch = audio.receive_json()["epoch"]
            audio.send_json({"epoch": epoch, "source_id": "test", "sample_rate": 16000,
                             "channels": 1, "format": "pcm_s16le"})
            assert audio.receive_json()["code"] == "PROVIDER_UNAVAILABLE"
        assert client.get(path + "/snapshot", headers=host).json()["asr_state"] == "DEGRADED"
        assert send("cursor.set", {"segment_id": "s2", "reason": "manual fallback"}).is_success
