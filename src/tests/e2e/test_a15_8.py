import os
import re
from pathlib import Path

from playwright.sync_api import expect
from test_a16_3 import login


def capture(page, name):
    if os.getenv("UX_CAPTURE"):
        root = Path("docs/a15-8")
        root.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=root / (name + ".png"))


def click(page, name):
    page.get_by_role("button", name=name, exact=True).click(timeout=2500)


def test_setup_team(page, local_server):
    login(page, local_server)
    page.get_by_role("link", name="开始团队排练").click()
    click(page, "四人样稿")
    click(page, "保存并核对分工")
    expect(page.get_by_text("已审核 0 / 7")).to_be_visible()
    expect(page.get_by_role("button", name="定稿并建房")).to_be_disabled()
    for i in range(7):
        expect(page.get_by_text(f"已审核 {i} / 7")).to_be_visible()
        if i == 2:
            expect(page.locator("del")).to_contain_text("小林")
            capture(page, "review")
        click(page, "确认本稿")
    expect(page.get_by_role("button", name="定稿并建房")).to_be_enabled()
    page.route("**/v1/sessions", lambda route: route.fulfill(status=503), times=1)
    page.once("dialog", lambda d: d.accept())
    click(page, "定稿并建房")
    click(page, "重试建房")
    click(page, "生成一次性邀请")
    expect(page.get_by_label("邀请链接")).to_have_value(re.compile(".+/join#room=.+"))
    page.get_by_role("link", name="进入主持台").click()
    expect(page.get_by_text("开场检查", exact=True)).to_be_visible()


def test_setup_blank(page, local_server):
    page.set_viewport_size({"width": 390, "height": 844})
    login(page, local_server)
    page.get_by_role("link", name="开始团队排练").click()
    click(page, "空白讲稿")
    page.locator("textarea").fill("我们开始。")
    page.once("dialog", lambda d: d.dismiss())
    click(page, "四人样稿")
    expect(page.locator("textarea")).to_have_value("我们开始。")
    page.get_by_label("总时长（秒）").fill("310")
    expect(page.get_by_text("还差 10 秒")).to_be_visible()
    page.get_by_label("总时长（秒）").fill("300")
    page.route("**/plans", lambda r: r.fulfill(status=500), times=1)
    click(page, "保存并核对分工")
    expect(page.get_by_role("alert")).to_be_visible()
    click(page, "保存并核对分工")
    expect(page.get_by_text("已审核 0 / 1")).to_be_visible()
    capture(page, "mobile")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    click(page, "确认本稿")
    expect(page.get_by_role("button", name="定稿并建房")).to_be_enabled()
    click(page, "修改分工与讲稿")
    page.locator("textarea").fill("修改后开始。")
    click(page, "保存并核对分工")
    expect(page.get_by_text("已审核 0 / 1")).to_be_visible()
    click(page, "确认本稿")
    created = []

    def drop_response(route):
        if route.request.method == "POST":
            created.append(route.fetch().json()["session_id"])
            route.abort()
        else:
            route.continue_()

    page.route("**/v1/sessions", drop_response)
    page.once("dialog", lambda d: d.accept())
    click(page, "定稿并建房")
    click(page, "重试建房")
    expect(page.get_by_role("link", name="进入主持台")).to_have_attribute("href", f"/sessions/{created[0]}/host")
    assert len(created) == 1
