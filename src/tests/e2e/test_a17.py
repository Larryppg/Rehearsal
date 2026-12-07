import re

from playwright.sync_api import expect

from test_a16 import HOST_SECRET, create_room


def test_public_browser_syncs_only_the_public_page(page, browser, local_server):
    room, _, path = create_room(local_server)
    room_id = room["session_id"]
    page.goto(local_server + "/sessions/" + room_id + "/host")
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()
    page.get_by_text("邀请成员或投影", exact=True).click()
    page.get_by_role("button", name="生成一次性邀请").click()
    link = page.get_by_label("邀请链接")
    expect(link).to_have_value(re.compile(r"#room="))
    with browser.new_context() as context:
        display = context.new_page()
        display.goto(link.input_value())
        display.get_by_role("button", name="加入房间").click()
        expect(display.get_by_role("heading", name="演讲投影")).to_be_visible()
        page.get_by_text("投影与翻页", exact=True).click()
        page.get_by_label("公开页").select_option("p1")
        expect(display.get_by_role("heading", name="第 1 页 · Part 1")).to_be_visible()
        token = display.evaluate("id => JSON.parse(sessionStorage.getItem('rehearsal.room.' + id)).token", room_id)
        snapshot = display.request.get(local_server + path + "/snapshot",
                                      headers={"Authorization": "Bearer " + token}).json()
        assert set(snapshot) == {"session_id", "phase", "source", "seq", "elapsed_ms", "slide_id",
                                 "public_slide", "public_caption"}
