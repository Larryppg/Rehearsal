from playwright.sync_api import expect

from c_preview import fixture_url, preview


def test_c01_persistent_simulation_and_design_states(preview):
    preview.get_by_role("button", name="设计规范").click()
    expect(preview.get_by_text("SIMULATION", exact=False).first).to_be_visible()
    for state in ("加载中", "空内容", "离线估计", "加载失败"):
        expect(preview.get_by_role("heading", name=state)).to_be_visible()
    expect(preview.get_by_role("button", name="离线时无法确认")).to_be_disabled()


def test_c01_keyboard_and_responsive_layout(preview):
    preview.keyboard.press("Tab")
    assert preview.evaluate("document.activeElement.tagName === 'BUTTON'")
    assert preview.evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth) >= 2")
    for width in (390, 1280):
        preview.set_viewport_size({"width": width, "height": 840})
        for name in ("控制台", "多轨复盘", "排练对比", "设计规范", "开关测试"):
            preview.get_by_role("button", name=name, exact=True).click()
            assert preview.evaluate("document.documentElement.scrollWidth <= innerWidth")
            expect(preview.locator(".simulation-banner")).to_be_visible()


def test_c01_contrast_and_touch_targets(preview):
    preview.get_by_role("button", name="设计规范").click()
    colors = preview.locator(".experience").first.evaluate("""el =>
        ['--panel', '--ink', '--muted', '--accent', '--confirm', '--warn', '--error'].map(
          name => getComputedStyle(el).getPropertyValue(name).trim())""")

    def luminance(hex_color):
        rgb = [int(hex_color[i:i+2], 16)/255 for i in (1, 3, 5)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return sum(a*b for a, b in zip(linear, (.2126, .7152, .0722)))

    for color in colors[1:]:
        assert (luminance(color) + .05) / (luminance(colors[0]) + .05) >= 4.5
    assert preview.get_by_role("button", name="控制台").bounding_box()["height"] >= 44
