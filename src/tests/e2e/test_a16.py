import json
from pathlib import Path

import httpx
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[3]
HOST_SECRET = "integration-test-only-0123456789abcdef"


def create_room(local_server):
    with httpx.Client(base_url=local_server) as client:
        auth = client.post("/api/v1/auth/host", json={"secret": HOST_SECRET}).json()
        access = {**auth, "actor_id": "host"}
        client.headers["Authorization"] = "Bearer " + access["token"]
        project = client.post("/api/v1/projects", json={"title": "Practice"}).json()
        payload = json.loads((ROOT / "src/tests/fixtures/session_simulation.json").read_text(encoding="utf-8"))["plan"]
        draft = client.post("/api/v1/projects/" + project["id"] + "/plans",
                            json={**payload, "status": "DRAFT"}).json()
        plan_url = "/api/v1/plans/" + draft["id"]
        assert client.post(plan_url + "/review", json={
            "variant_ids": [segment["variants"][0]["id"] for segment in draft["segments"]],
        }).is_success
        assert client.post(plan_url + "/freeze", json={"revision": draft["revision"]}).is_success
        room = client.post("/api/v1/sessions", json={"plan_rev": draft["id"], "mode": "REHEARSAL",
                           "source": "SIMULATION", "record_audio": False}).json()
    return room, access, "/api/v1/sessions/" + room["session_id"]


def test_manual_room_in_browser_and_refresh(page, local_server):
    room, access, path = create_room(local_server)
    page.goto(local_server + "/sessions/" + room["session_id"] + "/host")
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()
    page.get_by_role("button", name="开始演讲").click()
    expect(page.get_by_text("进行中", exact=False)).to_be_visible()
    page.get_by_role("button", name="暂停", exact=True).click()
    expect(page.get_by_role("button", name="继续演讲")).to_be_visible()
    page.reload()
    expect(page.get_by_role("button", name="继续演讲")).to_be_visible()
    page.get_by_role("button", name="继续演讲").click()
    page.get_by_label("当前发言人").select_option("b")
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="结束演讲").click()
    expect(page.get_by_text("已结束", exact=False)).to_be_visible()
    with httpx.Client(base_url=local_server, headers={"Authorization": "Bearer " + access["token"]}) as client:
        state = client.get(path + "/snapshot").json()
        assert state["phase"] == "ENDED" and state["active_speaker"] == "b"
        assert client.get("/api/v1/plans/" + room["plan_rev"]).json()["status"] == "FROZEN"
