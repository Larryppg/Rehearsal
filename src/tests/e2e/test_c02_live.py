"""C02 against isolated FastAPI, SQLite and real browser contexts, using synthetic scripts."""

import httpx
import pytest
from playwright.sync_api import expect

from test_a16 import HOST_SECRET, create_room


@pytest.fixture
def console_server(monkeypatch, request):
    monkeypatch.setenv("ENABLE_C_ENHANCED_CONSOLE", "true")
    return request.getfixturevalue("local_server")


def test_console_keeps_member_private_and_requires_both_approvals(page, browser, console_server):
    room, access, path = create_room(console_server)
    room_id = room["session_id"]
    page.goto(f"{console_server}/sessions/{room_id}/host")
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()
    host = page.get_by_role("region", name="专业主持台")
    expect(host).to_be_visible()
    expect(page.get_by_text("SIMULATION", exact=True)).to_be_visible()
    headers = {"Authorization": "Bearer " + access["token"]}
    with httpx.Client(base_url=console_server, headers=headers) as client, browser.new_context(
        viewport={"width": 360, "height": 760}
    ) as context:
        invite = client.post(path + "/invites", json={"role": "MEMBER", "member_id": "b"}).json()
        member = context.new_page()
        frames = []
        member.on("websocket", lambda socket: socket.on("framereceived", lambda frame: frames.append(frame)))
        member.goto(f"{console_server}/join#room={room_id}&code={invite['code']}")
        member.get_by_role("button", name="加入房间").click()
        own = member.get_by_role("region", name="专业成员提词")
        expect(own.get_by_text("The scheduler validates approved variants.")).to_be_visible()
        expect(member.get_by_text("SIMULATION", exact=True)).to_be_visible()
        expect(own.get_by_text("成员 A")).to_have_count(0)
        expect(own.get_by_role("button", name="主持确认")).to_have_count(0)
        assert member.evaluate("document.documentElement.scrollWidth <= innerWidth")

        host.get_by_role("button", name="开始演讲").click()
        expect(host.get_by_text("The system keeps mandatory claims intact.", exact=False).first).to_be_visible()
        page.get_by_text("手动调整预算", exact=True).click()
        budget = page.get_by_label("成员 B（秒）")
        budget.fill("149.5")
        expect(budget).to_have_value("149.5")
        page.get_by_role("button", name="提交预算提案").click()
        expect(own.get_by_text("请确认我的调整", exact=True)).to_be_visible()
        host.get_by_role("button", name="主持确认").click()
        expect(host.get_by_text("已确认 1 / 2", exact=True)).to_be_visible()
        assert client.get(path + "/snapshot").json()["budget_ms"]["b"] == 150000
        own.get_by_role("button", name="确认调整").click()
        expect(page.get_by_text("提案已应用", exact=True)).to_be_visible()
        assert client.get(path + "/snapshot").json()["budget_ms"]["b"] == 149500
        assert frames and all("mandatory claims intact" not in frame and "required_actor_ids" not in frame
                              for frame in frames)
        assert member.evaluate("document.documentElement.scrollWidth <= innerWidth")
