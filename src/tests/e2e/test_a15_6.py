"""Entirely synthetic, including the rehearsal clock. No speech input or server session."""
from pathlib import Path
import os

from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[3]


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def click(page, name):
    if name in ("加词", "跳段", "断线", "重连") and not button(page, name).is_visible():
        button(page, "更多情景").click(timeout=3000)
    button(page, name).click(timeout=3000)


def seek(page, seconds):
    page.get_by_role("slider").fill(str(seconds))


def shot(page, name):
    if os.getenv("A15_CAPTURE") == "1":
        page.screenshot(path=ROOT / "docs/a15-6" / (name + ".png"))


def portable(page, tmp_path, guided=False):
    path = tmp_path / "独立演示.html"
    path.write_bytes((ROOT / "product/interactive/Rehearsal.html").read_bytes())
    requests, errors = [], []
    page.on("request", lambda req: requests.append(req.url))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.clock.install()
    page.context.set_offline(True)
    page.set_viewport_size({"width": 1280, "height": 720})
    page.goto(path.as_uri())
    page.get_by_text("自由探索", exact=False).click()
    click(page, "一键体验演示" if guided else "我来处理")
    return lambda: (requests == [path.as_uri()] and not errors)


def test_roles_and_votes(page, tmp_path):
    clean = portable(page, tmp_path)
    seek(page, 14)
    shell = page.locator(".tour-shell")
    expect(shell).to_have_attribute("data-version", "原稿")
    for role in ["全局总览", "主持", "台上", "候场", "幕后", "观众", "复盘"]:
        click(page, role)
        expect(shell).to_have_attribute("data-speaker", "小林")
        expect(shell).to_have_attribute("data-version", "原稿")
        expect(page.get_by_role("slider")).to_have_value("14")
        if role in ("台上", "幕后", "观众"):
            expect(button(page, "模拟同意")).to_have_count(0)
            expect(page.locator(".tour-stage")).not_to_contain_text("白色的栅栏")
        if role == "观众":
            for secret in ["小夏", "预算", "原稿", "确认", "小林", "超时"]:
                expect(page.locator(".tour-stage")).not_to_contain_text(secret)
    click(page, "全局总览")
    shot(page, "overview")
    click(page, "候场")
    page.set_viewport_size({"width": 390, "height": 844})
    expect(button(page, "模拟同意")).to_be_in_viewport()
    shot(page, "mobile")
    click(page, "断线")
    expect(button(page, "模拟同意")).to_be_disabled()
    click(page, "重连")
    expect(button(page, "模拟同意")).to_be_enabled()
    click(page, "模拟同意")
    expect(shell).to_have_attribute("data-version", "精简稿")
    seek(page, 22)
    expect(shell).to_have_attribute("data-speaker", "小林")
    expect(page.locator(".orbit-strip")).to_contain_text("尚未换人")
    seek(page, 25)
    expect(shell).to_have_attribute("data-speaker", "小夏")
    expect(page.locator(".tour-stage")).to_contain_text("红色")
    seek(page, 13)
    expect(shell).to_have_attribute("data-version", "原稿")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:00")
    click(page, "回到决策点")
    click(page, "保留原稿")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:40")
    expect(page.locator(".tour-recap")).to_contain_text("上轮")
    assert clean()


def test_guide_offline_and_evidence(page, tmp_path):
    clean = portable(page, tmp_path, True)
    shot(page, "opening")
    page.clock.run_for(13000)
    expect(page.locator(".tour-shell")).to_contain_text("导览将模拟小夏同意")
    page.clock.run_for(27000)
    expect(page.locator(".tour-stage")).to_contain_text("场控概念预览")
    shot(page, "backstage")
    page.clock.run_for(13000)
    shot(page, "public")
    page.clock.run_for(8000)
    expect(page.locator("[data-actual]")).to_have_text("10:00")
    shot(page, "recap")
    click(page, "查看发言证据")
    expect(page.locator(".tour-recap")).to_contain_text("两个太阳")
    assert clean()


def test_mobile_navigation_and_projection(page, tmp_path):
    clean = portable(page, tmp_path, True)
    page.set_viewport_size({"width": 390, "height": 844})
    click(page, "暂停")
    seek(page, 2.5)
    shot(page, "mobile-start")
    seek(page, 25)
    click(page, "候场")
    expect(page.locator(".orbit-speaker")).to_contain_text("小夏")
    shot(page, "prompter")
    click(page, "只看 PPT")
    expect(page.locator(".tour-shell")).not_to_contain_text("小夏")
    expect(page.locator(".tour-shell")).not_to_contain_text("超时")
    click(page, "全屏")
    page.wait_for_function("!!document.fullscreenElement", timeout=2500)
    click(page, "全屏")
    click(page, "返回讲稿")
    expect(page.get_by_role("slider")).to_have_value("25")
    for role in ["全局总览", "主持", "候场", "台上", "幕后", "观众", "复盘"]:
        click(page, role)
        assert page.locator(".tour-stage").evaluate("el => el.scrollWidth <= el.clientWidth")
    assert clean()


def test_expiry_withdraw_and_impossible(page, tmp_path):
    portable(page, tmp_path)
    seek(page, 26)
    expect(page.locator(".tour-shell")).to_contain_text("已过期")
    click(page, "开场超时")
    click(page, "主持")
    click(page, "撤回提案")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:40")
    click(page, "回到决策点")
    click(page, "加词")
    expect(page.locator(".tour-shell")).to_contain_text("仍差 10 秒")
    expect(button(page, "模拟同意")).to_have_count(0)
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:50")


def test_elapsed_cost_and_protected_line(page, tmp_path):
    portable(page, tmp_path)
    click(page, "模拟同意")
    seek(page, 28)
    click(page, "忘词")
    page.clock.run_for(3000)
    click(page, "接着讲")
    click(page, "暂停")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:03")
    seek(page, 25)
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:03")
    click(page, "回到决策点")
    click(page, "模拟同意")
    seek(page, 25)
    click(page, "加词")
    click(page, "跳段")
    click(page, "复盘")
    expect(page.locator(".tour-recap")).to_contain_text("待核对")
    click(page, "台上")
    click(page, "补讲并定稿")
    seek(page, 60)
    expect(page.locator(".tour-recap")).to_contain_text("补讲")
    expect(page.locator("[data-actual]")).to_have_text("10:10")
    page.get_by_role("button", name="补讲定稿", exact=False).click()
    expect(page.locator(".orbit-proof")).to_contain_text("模拟发言 · 红色草地")
    page.get_by_role("button", name="跳过必讲句", exact=False).click()
    expect(page.locator(".orbit-proof")).to_contain_text("无定稿")


def test_words_after_approval_and_offline_rejection(page, tmp_path):
    clean = portable(page, tmp_path)
    click(page, "模拟同意")
    seek(page, 37)
    click(page, "加词")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:10")
    click(page, "回到决策点")
    click(page, "保留原稿")
    click(page, "继续")
    page.clock.run_for(49000)
    expect(page.locator("[data-actual]")).to_have_text("10:40")
    expect(page.locator(".tour-recap")).to_contain_text("上轮 · 已同步 · 10:10")
    assert clean()


def test_joint_review_and_late_reconnect(page, tmp_path):
    clean = portable(page, tmp_path)
    shell = page.locator(".tour-shell")
    click(page, "暂缓批准")
    click(page, "模拟同意")
    expect(shell).to_have_attribute("data-version", "原稿")
    expect(page.locator(".tour-decision")).to_contain_text("等待主持")
    click(page, "主持批准")
    expect(shell).to_have_attribute("data-version", "精简稿")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:00")
    click(page, "回到决策点")
    click(page, "断线")
    click(page, "继续")
    page.clock.run_for(12500)
    click(page, "重连")
    expect(shell).to_have_attribute("data-version", "原稿")
    expect(page.locator(".orbit-strip")).to_contain_text("已过期")
    expect(button(page, "模拟同意")).to_have_count(0)
    assert clean()


def test_partial_rate_cost_and_camera(page, tmp_path):
    portable(page, tmp_path, True)
    page.clock.run_for(2300)
    expect(page.locator("mark")).to_contain_text("影子")
    expect(page.locator(".tour-live")).to_contain_text("两个太阳")
    page.clock.run_for(2000)
    expect(page.locator("mark")).to_contain_text("恒星")
    click(page, "候场")
    page.clock.run_for(18500)
    expect(page.locator(".tour-shell")).to_have_attribute("data-version", "原稿")
    expect(page.locator(".tour-decision")).to_contain_text("4 / 5")
    click(page, "模拟同意")
    seek(page, 30)
    click(page, "语速太慢")
    page.clock.run_for(3000)
    click(page, "恢复语速")
    click(page, "暂停")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:01")
    seek(page, 10)
    click(page, "主持")
    seek(page, 60)
    expect(page.locator("[data-actual]")).to_have_text("10:01")
