from pathlib import Path
import json

import httpx
from playwright.sync_api import expect

from test_a16 import HOST_SECRET, create_room

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/session_simulation.json"


def test_host_and_affected_members_see_the_same_applied_budget(page, browser, local_server):
    state, access, path = create_room(local_server)
    room = state["session_id"]
    host = {"Authorization": "Bearer " + access["token"]}
    members = json.loads(FIXTURE.read_text(encoding="utf-8"))["plan"]["members"]
    names = {member["id"]: member["display_name"] for member in members}

    with browser.new_context() as b_context, browser.new_context() as c_context, httpx.Client(base_url=local_server) as client:
        peers = []
        for key, context in (("b", b_context), ("c", c_context)):
            invite = client.post(path + "/invites", headers=host, json={"role": "MEMBER", "member_id": key}).json()
            peer = context.new_page()
            peer.goto(local_server + f"/join#room={room}&code={invite['code']}")
            peer.get_by_role("button", name="加入房间").click()
            expect(peer.get_by_text("已同步", exact=True)).to_be_visible()
            peers.append(peer)

        page.goto(local_server + "/sessions/" + room + "/host")
        page.get_by_label("主持密钥").fill(HOST_SECRET)
        page.get_by_role("button", name="连接工作台").click()
        page.get_by_text("手动调整预算", exact=True).click()
        page.get_by_label(names["b"] + "（秒）").fill("151")
        page.get_by_label(names["c"] + "（秒）").fill("179")
        page.get_by_role("button", name="提交预算提案").click()
        expect(page.get_by_role("heading", name="预算提案")).to_be_visible()
        page.get_by_role("button", name="主持确认").click()
        peers[0].get_by_role("button", name="确认调整").click()
        unchanged = client.get(path + "/snapshot", headers=host).json()
        assert unchanged["budget_ms"] == state["budget_ms"]
        peers[1].get_by_role("button", name="确认调整").click()
        expect(page.get_by_text("提案已应用", exact=True)).to_be_visible()
        applied = client.get(path + "/snapshot", headers=host).json()
        assert applied["budget_ms"]["b"] == 151000
        assert applied["budget_ms"]["c"] == 179000
        assert sum(applied["budget_ms"].values()) + applied["reserve_ms"] == 600000
