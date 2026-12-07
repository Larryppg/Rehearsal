from playwright.sync_api import expect

from test_a16 import HOST_SECRET, create_room


def test_baseline_browser_opens_replay_after_authoritative_session(page, local_server):
    session, _, _ = create_room(local_server)
    page.goto(local_server + "/sessions/" + session["session_id"] + "/host")
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()
    page.get_by_role("button", name="开始演讲").click()
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="结束演讲").click()
    page.get_by_role("link", name="查看复盘").click()
    expect(page.get_by_role("heading", name="演讲复盘")).to_be_visible()
    expect(page.get_by_role("heading", name="事件时间线")).to_be_visible()
    expect(page.get_by_text("本次未保存录音")).to_be_visible()
    expect(page.get_by_text("SIMULATION", exact=True)).to_be_visible()
