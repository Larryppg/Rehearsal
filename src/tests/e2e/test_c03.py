from playwright.sync_api import expect

from c_preview import fixture_url, preview


def test_c03_timeline_click_locates_the_cited_final(preview):
    preview.get_by_role("button", name="多轨复盘").click()
    expect(preview.get_by_text("无可回听录音", exact=False)).to_be_visible()
    for lane in ("会话", "发言人", "转录", "论点", "公开页", "预测", "干预", "缺口", "录音"):
        expect(preview.locator(".xp-lane > span", has_text=lane)).to_be_visible()
    preview.get_by_role("button", name="论点 00:08.000 c2 · 已讲").click()
    preview.get_by_role("button", name="转录证据 00:04.500 · chunk2").click()
    expect(preview.locator(".xp-evidence")).to_contain_text("We also describe a historical example.")
    expect(preview.get_by_label("拖动定位时间")).to_have_value("4500")


def test_c03_zoom_keyboard_and_scrub(preview):
    preview.get_by_role("button", name="多轨复盘").click()
    preview.get_by_label("时间轴缩放").fill("4")
    assert preview.locator(".xp-viewport").evaluate("box => box.scrollWidth > 3*box.clientWidth")
    preview.get_by_label("拖动定位时间").fill("7800")
    expect(preview.locator(".xp-evidence")).to_contain_text("c2 · 已讲")
    preview.get_by_role("button", name="上一条").press("Enter")
    expect(preview.get_by_label("拖动定位时间")).to_have_value("4500")
    expect(preview.locator(".simulation-banner")).to_be_visible()
