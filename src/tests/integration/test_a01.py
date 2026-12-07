from fastapi.testclient import TestClient

from rehearsal.main import create_app


def test_health_and_web_entrypoint(tmp_path):
    (tmp_path / "index.html").write_text("<title>Rehearsal</title>", encoding="utf-8")
    client = TestClient(create_app(dist=tmp_path))
    assert client.get("/api/v1/health").json() == {
        "status": "ok", "asr": "UNAVAILABLE", "version": "0.1.0",
    }
    assert client.get("/").text == "<title>Rehearsal</title>"
    assert client.get("/api/v1/missing").status_code == 404
