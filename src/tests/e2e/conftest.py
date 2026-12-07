import pytest

from src.scripts.local_test_server import local_server as serve_local


@pytest.fixture
def local_server(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("HOST_SECRET", "integration-test-only-0123456789abcdef")
    monkeypatch.delenv("PUBLIC_ORIGIN", raising=False)
    with serve_local(tmp_path) as url:
        yield url
