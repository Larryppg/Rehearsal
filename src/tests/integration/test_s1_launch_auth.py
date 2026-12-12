from concurrent.futures import ThreadPoolExecutor
import secrets
from threading import Barrier
from time import monotonic

from fastapi.testclient import TestClient
import pytest

from rehearsal import launch_ticket
from rehearsal.launch_ticket import LocalLaunch, TICKET_SECONDS
from rehearsal.main import create_app


STARTUP = "/api/v1/auth/host/startup"
LOGOUT = "/api/v1/auth/host/logout"
PROJECTS = "/api/v1/projects"


@pytest.fixture
def host_secret(monkeypatch):
    value = secrets.token_urlsafe(32)
    monkeypatch.setenv("HOST_SECRET", value)
    monkeypatch.setenv("APP_ENV", "development")
    return value


def loopback_client(db, launch, *, ip="127.0.0.1", origin=None):
    app = create_app(data_path=db, local_launch=launch)
    return TestClient(app, client=(ip, 10000), base_url=origin or launch.origin)


def redeem(client, launch, ticket):
    return client.post(STARTUP, json={"ticket": ticket}, headers={"Origin": launch.origin})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_concurrent_exchange_issues_one_host_and_logout_revokes_only_that_token(tmp_path, host_secret):
    launch = LocalLaunch(secrets.token_hex(16), 8100)
    ticket = launch.mint(host_secret)
    with loopback_client(tmp_path / "db.sqlite", launch) as client, ThreadPoolExecutor(2) as pool:
        assert client.get(PROJECTS).status_code == 401
        assert client.post(STARTUP, json={}).status_code == 403
        gate = Barrier(2)

        def exchange():
            gate.wait(timeout=5)
            return redeem(client, launch, ticket)

        attempts = [pool.submit(exchange) for _ in range(2)]
        responses = sorted((attempt.result(timeout=7) for attempt in attempts), key=lambda r: r.status_code)
        assert [response.status_code for response in responses] == [200, 401]
        assert responses[0].headers["cache-control"] == "no-store"

        first = bearer(responses[0].json()["token"])
        repeat = redeem(client, launch, launch.mint(host_secret))
        assert repeat.status_code == 200
        second = bearer(repeat.json()["token"])
        assert client.get(PROJECTS, headers=first).status_code == 200
        assert client.post(LOGOUT, headers=first).status_code == 204
        assert client.get(PROJECTS, headers=first).status_code == 401
        assert client.get(PROJECTS, headers=second).status_code == 200
        assert redeem(client, launch, ticket).status_code == 401


def test_expired_tampered_and_prior_instance_proofs_fail(tmp_path, monkeypatch, host_secret):
    old = LocalLaunch(secrets.token_hex(16), 8100)
    db = tmp_path / "db.sqlite"
    with loopback_client(db, old) as client:
        live_ticket = old.mint(host_secret)
        wrong_signature = live_ticket[:-1] + ("1" if live_ticket[-1] == "0" else "0")
        assert redeem(client, old, wrong_signature).status_code == 401
        with monkeypatch.context() as earlier:
            earlier.setattr(launch_ticket, "monotonic", lambda: monotonic() - TICKET_SECONDS - 2)
            expired_ticket = old.mint(host_secret)
        assert redeem(client, old, expired_ticket).status_code == 401

    replacement = LocalLaunch(secrets.token_hex(16), old.port)
    with loopback_client(db, replacement) as client:
        assert redeem(client, replacement, live_ticket).status_code == 401
        assert redeem(client, replacement, replacement.mint(host_secret)).status_code == 200


def test_exact_direct_loopback_required(tmp_path, host_secret):
    launch = LocalLaunch(secrets.token_hex(16), 8100)
    db = tmp_path / "db.sqlite"
    ticket = launch.mint(host_secret)
    form = {"ticket": ticket}
    with loopback_client(db, launch, ip="192.0.2.25") as client:
        assert redeem(client, launch, ticket).status_code == 403
    with loopback_client(db, launch) as client:
        for headers in (
            {},
            {"Origin": "http://localhost:8100"},
            {"Origin": launch.origin, "Host": "localhost:8100"},
            {"Origin": launch.origin, "Forwarded": "for=192.0.2.25"},
            {"Origin": launch.origin, "X-Forwarded-For": "127.0.0.1"},
        ):
            assert client.post(STARTUP, json=form, headers=headers).status_code == 403
        assert redeem(client, launch, ticket).status_code == 200


def test_manual_and_production_modes_and_role_invites_keep_regular_auth(tmp_path, host_secret, monkeypatch):
    launch = LocalLaunch(secrets.token_hex(16), 8100)
    db = tmp_path / "db.sqlite"
    ticket = launch.mint(host_secret)
    with TestClient(create_app(data_path=db), base_url=launch.origin, client=("127.0.0.1", 10000)) as client:
        assert redeem(client, launch, ticket).status_code == 403
        manual = client.post("/api/v1/auth/host", json={"secret": host_secret})
        assert manual.status_code == 200
        host = bearer(manual.json()["token"])
        created = client.post("/api/v1/sessions/quick", headers=host, json={
            "script": "本机登录回归讲稿。", "request_id": secrets.token_hex(16),
        })
        assert created.status_code == 201
        session = "/api/v1/sessions/" + created.json()["session_id"]
        invite = client.post(session + "/invites", headers=host, json={"role": "DISPLAY", "member_id": None})
        assert invite.status_code == 201
        joined = client.post(session + "/join", json={"code": invite.json()["code"]})
        assert joined.status_code == 200
        display = bearer(joined.json()["token"])
        assert joined.json()["role"] == "DISPLAY"
        assert client.get(PROJECTS, headers=display).status_code == 403
        assert client.post(LOGOUT, headers=display).status_code == 403
        assert client.get(PROJECTS, headers=host).status_code == 200

    monkeypatch.setenv("APP_ENV", "production")
    with loopback_client(db, launch) as client:
        assert redeem(client, launch, ticket).status_code == 403
        assert client.post("/api/v1/auth/host", json={"secret": host_secret}).status_code == 403
    with loopback_client(db, launch, origin="https://127.0.0.1:8100") as client:
        assert client.post("/api/v1/auth/host", json={"secret": host_secret}).status_code == 200
