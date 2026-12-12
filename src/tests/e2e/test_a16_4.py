import os
from pathlib import Path

from playwright.sync_api import expect
from test_a16_3 import login
from test_a15_8 import click


def test_decision_fold(page, browser, local_server):
    page.set_viewport_size({"width": 1280, "height": 720})
    login(page, local_server)
    page.get_by_role("link", name="开始团队排练").click()
    click(page, "四人样稿")
    click(page, "保存并核对分工")
    for i in range(7):
        expect(page.get_by_text(f"已审核 {i} / 7")).to_be_visible()
        click(page, "确认本稿")
    page.once("dialog", lambda d: d.accept())
    click(page, "定稿并建房")
    page.get_by_label("邀请讲者").select_option(label="B · 方案")
    click(page, "生成一次性邀请")
    link = page.get_by_label("邀请链接").input_value()
    page.get_by_role("link", name="进入主持台").click()
    with browser.new_context(viewport={"width": 390, "height": 844}) as ctx:
        peer = ctx.new_page()
        peer.goto(link)
        click(peer, "加入房间")
        expect(peer.get_by_text("已同步", exact=True)).to_be_visible()
        click(page, "开始演讲")
        page.get_by_text("手动调整预算", exact=True).click()
        page.get_by_label("第 2 段 · B · 方案").select_option(label="精简稿")
        page.get_by_label("B · 方案（秒）").fill("130")
        click(page, "提交预算提案")
        expect(peer.locator("del")).to_be_visible()
        page.evaluate("scrollTo(0,0)")
        expect(page.locator(".live-cue")).to_contain_text("自习室", timeout=2000)
        expect(page.locator(".host-decision")).to_contain_text("待确认")
        expect(peer.locator(".entry-clock")).to_contain_text("上台")
        expect(peer.locator(".proposal-card")).to_contain_text("还可确认")
        expect(peer.locator(".script-change")).to_contain_text("下一句")
        for screen, action in [(page, "主持确认"), (peer, "确认调整"), (peer, "拒绝 · 保留原稿")]:
            expect(screen.get_by_role("button", name=action, exact=True)).to_be_in_viewport(ratio=1)
            assert screen.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if os.getenv("UX_CAPTURE"):
            out = Path("docs/a16-4")
            out.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=out / "host.png")
            peer.screenshot(path=out / "member.png")
        click(page, "主持确认")
        expect(page.locator(".host-decision")).to_contain_text("待确认 · B · 方案")
        expect(peer.locator(".script-text")).to_contain_text("小林")
        click(page, "撤回")
        expect(peer.locator(".proposal-card")).to_have_count(0)
        expect(peer.locator(".script-text")).to_contain_text("小林")
