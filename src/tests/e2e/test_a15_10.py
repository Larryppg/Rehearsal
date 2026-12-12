import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect
from test_a16_3 import login
from test_a15_8 import click


def capture(page, name):
    if os.getenv("STAGE_CAPTURE"):
        root = Path("docs/a15-10")
        root.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=root / (name + ".png"), full_page=True)


@pytest.mark.parametrize("agree", [True, False])
def test_live_pitch(page, browser, local_server, agree):
    page.set_viewport_size({"width": 1366, "height": 800})
    login(page, local_server)
    page.get_by_role("link", name="现场路演").click(timeout=3500)
    capture(page, "start")
    click(page, "审核并定稿建房")
    with browser.new_context(viewport={"width": 390, "height": 844}) as peer, browser.new_context() as screen:
        member, display = peer.new_page(), screen.new_page()
        for tab, name in [(member, "邀请讲者"), (display, "邀请投影")]:
            click(page, name)
            link = page.get_by_label("一次性链接")
            expect(link).to_be_visible()
            tab.goto(link.input_value())
            click(tab, "加入房间")
            expect(tab).to_have_url(re.compile("/sessions/"))
        expect(member.locator(".script-text")).to_contain_text("倒计时")
        click(page, "开始路演")
        if not agree:
            click(page, "暂停")
            click(page, "继续")
            click(page, "提议缩短 15 秒")
            click(page, "撤回")
            expect(page.locator(".stage-result")).to_contain_text("已撤回")
        click(page, "公开第 2 页")
        expect(display.locator("h1")).to_contain_text("谁能改稿")
        click(page, "提议缩短 15 秒")
        click(page, "主持确认")
        expect(member.locator("del")).to_contain_text("倒计时")
        expect(member.locator(".script-text")).to_contain_text("倒计时")
        expect(display.locator("body")).not_to_contain_text("倒计时")
        expect(display.locator("body")).not_to_contain_text("预算")
        capture(page, "vote")
        capture(member, "member")
        click(member, "确认调整" if agree else "拒绝 · 保留原稿")
        expect(page.locator(".stage-result")).to_contain_text("已应用" if agree else "已拒绝")
        script = member.locator(".script-text")
        expect(script).to_contain_text("双方确认")
        if agree:
            expect(script).not_to_contain_text("倒计时")
        else:
            expect(script).to_contain_text("倒计时")
        page.reload()
        expect(page.locator(".stage-result")).to_contain_text("已应用" if agree else "已拒绝")
        click(page, "交给讲者")
        click(page, "进入讲者段落")
        expect(member.get_by_text("轮到你发言")).to_be_visible()
        click(page, "交给收尾")
        click(page, "进入收尾段落")
        click(page, "公开第 3 页")
        expect(display.locator("h1")).to_contain_text("每次决定")
        page.once("dialog", lambda d: d.accept())
        click(page, "结束并保存")
        expect(page.get_by_text("本场已结束")).to_be_visible()
        expect(page.locator(".st-log")).to_contain_text("讲者 确认调整，新预算已生效" if agree else "讲者 已拒绝")
        page.locator(".st-engine summary").click()
        capture(page, "accepted" if agree else "rejected")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("link", name="查看事件复盘").click()
        expect(page.locator(".replay-events li").first).to_be_visible()


def test_stage_local_windows(page, local_server):
    login(page, local_server)
    page.get_by_role("link", name="现场路演").click()
    click(page, "审核并定稿建房")
    for invite, role in [("邀请讲者", "member"), ("邀请投影", "display")]:
        click(page, invite)
        with page.context.expect_page(timeout=5000) as opened:
            page.get_by_role("link", name="新窗口加入").click()
        tab = opened.value
        click(tab, "加入房间")
        expect(tab).to_have_url(re.compile("/" + role + "$"))
        assert tab.evaluate("window.opener === null")
        tab.goto(local_server + "/stage")
        expect(tab.get_by_label("主持密钥")).to_be_visible()
    expect(page.get_by_role("button", name="开始路演")).to_be_enabled()
