import os
from pathlib import Path

from playwright.sync_api import expect
from test_a16 import HOST_SECRET

ROOT = Path(__file__).resolve().parents[3]


def btn(page, name):
    return page.get_by_role("button", name=name, exact=True)


def capture(page, name):
    if os.getenv("UX_CAPTURE"):
        page.screenshot(path=ROOT / "docs/a15-7" / (name + ".png"))


def test_entry_keeps_input(page, local_server):
    page.set_viewport_size({"width": 1280, "height": 720})
    page.goto(local_server)
    start = btn(page, "看 60 秒演示")
    expect(start).to_be_in_viewport(timeout=2000)
    capture(page, "home")
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    start.click()
    expect(page.get_by_role("dialog")).to_contain_text("自习室")
    page.keyboard.press("Escape")
    expect(start).to_be_focused()
    btn(page, "连接工作台").click()
    expect(page.get_by_role("link", name="开始团队排练")).to_be_in_viewport()
    page.get_by_label("讲稿", exact=True).fill("我的未保存试讲稿")
    start.click()
    expect(page.get_by_role("dialog")).not_to_contain_text("我的未保存试讲稿")
    btn(page, "退出演示").click()
    expect(page.get_by_label("讲稿", exact=True)).to_have_value("我的未保存试讲稿")
    expect(start).to_be_focused()


def test_portable_story(page, tmp_path):
    offline = tmp_path / "main.html"
    offline.write_bytes((ROOT / "product/interactive/Rehearsal.html").read_bytes())
    requests, errors = [], []
    page.on("request", lambda r: requests.append(r.url))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.context.set_offline(True)
    page.clock.install()
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto(offline.as_uri())
    btn(page, "看 60 秒演示").click(timeout=3000)
    dialog = page.get_by_role("dialog")
    for seconds, text in [(6,"临时识别"), (8,"10:40"), (9,"只演示主流程"), (10,"系统会自动释放座位"), (10,"4 / 5")]:
        page.clock.run_for(seconds * 1000)
        expect(dialog).to_contain_text("SIMULATION · 模拟")
        expect(dialog).to_contain_text(text)
    assert dialog.get_by_role("button").count() <= 5
    expect(dialog).to_contain_text("导览将模拟 D 同意")
    capture(page, "decision")
    page.clock.run_for(18000)
    expect(dialog).to_contain_text("09:58")
    capture(page, "result")
    page.set_viewport_size({"width": 390, "height": 844})
    btn(page, "回到决策点").click()
    expect(btn(page, "保留原稿")).to_be_in_viewport()
    capture(page, "mobile")
    btn(page, "保留原稿").click()
    page.clock.run_for(19000)
    expect(dialog).to_contain_text("已拒绝")
    expect(dialog).not_to_contain_text("09:58")
    btn(page, "回到决策点").click()
    btn(page, "继续").click()
    page.clock.run_for(19000)
    expect(dialog).to_contain_text("已过期")
    btn(page, "回到决策点").click()
    btn(page, "同意调整").click()
    page.clock.run_for(19000)
    expect(dialog).to_contain_text("09:58")
    assert requests == [offline.as_uri()] and not errors


def test_keyboard_and_withdraw(page, local_server):
    page.clock.install()
    page.goto(local_server + "/demo")
    page.keyboard.press("Space")
    page.get_by_role("slider").fill("34")
    expect(page.locator(".pitch")).to_contain_text("B · 方案")
    capture(page, "script")
    page.get_by_role("slider").fill("43")
    btn(page, "更多").click()
    assert page.locator(".pitch").get_by_role("button").count() <= 5
    btn(page, "主持撤回").click()
    page.clock.run_for(19000)
    expect(page.locator(".pitch")).to_contain_text("已撤回")
    expect(page.locator(".pitch")).not_to_contain_text("09:58")
