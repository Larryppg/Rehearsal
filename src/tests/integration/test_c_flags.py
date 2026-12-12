from fastapi.testclient import TestClient

from rehearsal.main import create_app


def test_only_known_enabled_experience_flags_are_exposed(monkeypatch, tmp_path):
    for name in ("ENABLE_C_REPLAY_STUDIO", "ENABLE_REPLAY_STUDIO", "ENABLE_C_ENHANCED_CONSOLE", "ENABLE_C_COMPARISON"):
        monkeypatch.delenv(name, raising=False)
    path = "/api/v1/experience/flags"
    with TestClient(create_app(data_path=tmp_path / "flags.sqlite")) as client:
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == {
            "ENABLE_C_REPLAY_STUDIO": False,
            "ENABLE_C_ENHANCED_CONSOLE": False,
            "ENABLE_C_COMPARISON": False,
        }
    monkeypatch.setenv("ENABLE_C_ENHANCED_CONSOLE", "true")
    monkeypatch.setenv("ENABLE_C_COMPARISON", "false")
    monkeypatch.setenv("ENABLE_C_REPLAY_STUDIO", "typo")
    monkeypatch.setenv("ENABLE_C_UNRELATED", "true")
    with TestClient(create_app(data_path=tmp_path / "flags.sqlite")) as client:
        assert client.get(path).json() == {**response.json(), "ENABLE_C_ENHANCED_CONSOLE": True}
