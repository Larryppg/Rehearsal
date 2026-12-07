from test_a05 import invite, make_room

from fastapi.testclient import TestClient

from rehearsal.main import create_app


def test_budget_applies_only_after_every_affected_actor_approves(tmp_path, monkeypatch):
    with TestClient(create_app(data_path=tmp_path / "data.sqlite")) as client:
        access, host, state, path = make_room(client, monkeypatch)
        b = invite(client, path, host, "MEMBER", "b")
        c = invite(client, path, host, "MEMBER", "c")
        budgets = {**state["budget_ms"], "b": state["budget_ms"]["b"] + 1000, "c": state["budget_ms"]["c"] - 1000}

        def send(actor, action, payload, cmd):
            return client.post(path + "/commands", headers={"Authorization": "Bearer " + actor["token"]},
                               json={"command_id": cmd, "session_id": state["session_id"], "actor_id": actor["actor_id"],
                                     "expected_state_rev": state["state_rev"], "action": action, "payload": payload})

        assert send(access, "proposal.create", {
            "kind": "MANUAL_BUDGET", "budget_ms": budgets, "selected_variants": state["selected_variants"],
            "reserve_ms": 0, "reason": "manual test",
        }, "create").is_success
        pending = client.get(path + "/snapshot", headers=host).json()
        assert pending["budget_ms"] == state["budget_ms"]
        decision = {"proposal_id": pending["proposal"]["id"]}
        assert send(access, "proposal.approve", decision, "host-yes").is_success
        assert send(b, "proposal.approve", decision, "b-yes").is_success
        assert client.get(path + "/snapshot", headers=host).json()["budget_ms"] == state["budget_ms"]
        applied = send(c, "proposal.approve", decision, "c-yes")
        assert applied.is_success
        assert send(c, "proposal.approve", decision, "c-yes").json() == applied.json()
        actual = client.get(path + "/snapshot", headers=host).json()
        assert actual["proposal"]["status"] == "APPLIED"
        assert actual["budget_ms"] == budgets
