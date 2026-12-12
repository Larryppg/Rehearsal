"""The built-in demo runs entirely in the browser, separate from the real rehearsal."""
from pathlib import Path

from playwright.sync_api import expect

from test_a16 import HOST_SECRET


def test_demo_from_login_autoplays_locally(page, local_server):
    requests, errors = [], []
    page.on("request", lambda request: requests.append(request.url))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("""window.micAttempts = 0;
        navigator.mediaDevices.getUserMedia = () => { ++window.micAttempts; throw Error('mic'); };
    """)
    page.clock.install()
    page.set_viewport_size({"width": 1280, "height": 720})
    page.goto(local_server)
    page.get_by_text("自由探索", exact=False).click()
    start = page.get_by_role("button", name="一键体验演示")
    expect(start).to_be_in_viewport(timeout=2500)
    start.click()
    demo = page.get_by_role("dialog")
    expect(demo).to_contain_text("SIMULATION")
    expect(demo.locator("mark")).to_contain_text("影子")
    page.wait_for_function("Array.from(document.images).filter(i => i.naturalWidth > 0).length >= 4")
    page.context.set_offline(True)
    page.clock.run_for(4100)
    expect(demo.locator("mark")).to_contain_text("恒星")
    page.keyboard.press("Space")
    page.clock.run_for(13000)
    expect(demo.locator("mark")).to_contain_text("恒星")
    page.keyboard.press("Space")
    page.clock.run_for(8000)
    expect(demo).to_contain_text("4 / 5")
    expect(demo).to_contain_text("10:40")
    for planet, script in [("Kepler-186f", "红色"), ("PSO J318.5-22", "流浪"), ("Earth", "地球")]:
        page.clock.run_for(12000)
        expect(demo).to_contain_text(planet)
        expect(demo.locator("mark")).to_contain_text(script)
        expect(demo).to_contain_text("5 / 5")
        assert demo.evaluate("e => e.scrollHeight <= e.clientHeight")
    page.clock.run_for(12000)
    expect(demo).to_contain_text("演示复盘")
    expect(demo).to_contain_text("10:00")
    expect(demo).to_contain_text("02:10")
    demo.get_by_role("button", name="再演一次").click()
    expect(demo.locator("mark")).to_contain_text("影子")
    page.keyboard.press("Escape")
    expect(demo).not_to_be_visible()
    assert page.evaluate("micAttempts === 0 && sessionStorage.length === 0")
    assert all(url.startswith(local_server + "/") and "/api/" not in url for url in requests)
    assert not errors


def test_quick_demo_keeps_draft_and_can_decline(page, local_server):
    page.goto(local_server)
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()
    page.get_by_label("讲稿", exact=True).fill("尚未保存的私人草稿")
    page.get_by_text("自由探索", exact=False).click()
    page.get_by_role("button", name="一键体验演示").click()
    demo = page.get_by_role("dialog")
    expect(demo).not_to_contain_text("私人草稿")
    page.keyboard.press("ArrowRight")
    demo.get_by_role("button", name="保留原稿").click()
    expect(demo).to_contain_text("02:30")
    expect(demo).to_contain_text("白色的栅栏")
    for _ in range(3):
        page.keyboard.press("ArrowRight")
    expect(demo).to_contain_text("演示复盘")
    expect(demo).to_contain_text("10:40")
    page.keyboard.press("Home")
    page.keyboard.press("ArrowRight")
    demo.get_by_role("button", name="模拟同意").click()
    expect(demo).to_contain_text("02:10")
    expect(demo).not_to_contain_text("白色的栅栏")
    demo.get_by_role("button", name="退出演示").click()
    expect(page.get_by_label("讲稿", exact=True)).to_have_value("尚未保存的私人草稿")


def test_demo_direct_link_and_projection(page, local_server):
    page.goto(local_server + "/demo?explore")
    page.get_by_role("button", name="暂停", exact=True).click()
    page.get_by_role("button", name="只看 PPT").click()
    expect(page.locator("mark")).to_have_count(0)
    expect(page.locator("body")).to_contain_text("SIMULATION")
    page.keyboard.press("ArrowRight")
    expect(page.locator("body")).to_contain_text("Kepler-186f")
    page.get_by_role("button", name="返回讲稿").click()
    page.keyboard.press("Home")
    for width, height in [(390, 844), (1366, 640)]:
        page.set_viewport_size({"width": width, "height": height})
        for _ in range(6):
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if width > 1000:
                assert page.evaluate("document.documentElement.scrollHeight <= innerHeight")
            page.keyboard.press("ArrowRight")
        page.keyboard.press("Home")
    page.get_by_role("button", name="退出演示").click()
    expect(page.get_by_role("heading", name="主持登录")).to_be_visible()


def test_seek_interrupt_and_recover(page, local_server):
    page.clock.install()
    page.goto(local_server + "/demo?explore")
    slider = page.get_by_role("slider", name="演讲进度")
    expect(slider).to_be_visible(timeout=2000)
    page.get_by_role("button", name="暂停", exact=True).click()
    slider.fill("25")
    expect(page.locator("mark")).to_contain_text("红色")
    expect(page.locator(".tour-slide")).to_contain_text("Kepler-186f")
    box = slider.bounding_box()
    page.mouse.move(box["x"] + .42 * box["width"], box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + .65 * box["width"], box["y"] + box["height"] / 2)
    page.mouse.up()
    expect(page.locator(".tour-slide")).to_contain_text("PSO J318.5-22")
    slider.fill("36")
    page.get_by_role("button", name="继续", exact=True).click()
    page.get_by_role("button", name="忘词", exact=True).click()
    frozen = slider.input_value()
    page.clock.run_for(3200)
    expect(slider).to_have_value(frozen)
    expect(page.locator(".tour-live")).to_contain_text("停顿")
    expect(page.locator(".tour-response")).to_contain_text("流浪")
    page.get_by_role("button", name="脱稿", exact=True).click()
    page.clock.run_for(4100)
    expect(slider).to_have_value(frozen)
    expect(page.locator("mark")).to_contain_text("流浪")
    expect(page.locator(".tour-live")).to_contain_text("地铁")
    expect(page.locator(".tour-response")).to_contain_text("无法匹配")
    page.get_by_role("button", name="回到原稿").click()
    expect(page.locator(".tour-live")).to_contain_text("流浪")
    page.get_by_role("button", name="语速太慢").click()
    start = float(slider.input_value())
    page.clock.run_for(3000)
    slow = float(slider.input_value()) - start
    assert 1.5 < slow < 2.4
    expect(page.locator(".tour-response")).to_contain_text("超时")
    page.get_by_role("button", name="语速太快").click()
    start = float(slider.input_value())
    page.clock.run_for(3000)
    assert 4 < float(slider.input_value()) - start < 5
    expect(page.locator(".tour-response")).to_contain_text("放慢")
    slider.fill("49")
    expect(page.locator(".tour-response")).to_have_count(0)
    expect(page.locator("mark")).to_contain_text("地球")
    page.get_by_role("button", name="开场超时").click()
    expect(page.locator(".tour-decision")).to_contain_text("4 / 5")
    page.get_by_role("button", name="保留原稿").click()
    slider.fill("53")
    expect(page.locator(".tour-note")).to_contain_text("保留原稿")
    slider.fill("60")
    expect(page.locator(".tour-recap")).to_contain_text("10:40")
    slider.fill("0")
    expect(page.locator("mark")).to_contain_text("影子")


def test_single_file_without_network_or_local_voice(page, tmp_path):
    source = Path(__file__).resolve().parents[3] / "product/interactive/Rehearsal.html"
    portable = tmp_path / "双击体验.html"
    portable.write_bytes(source.read_bytes())
    requests, errors = [], []
    page.on("request", lambda request: requests.append(request.url))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("""window.remoteCalls = 0;
        window.speechSynthesis.getVoices = () => [{localService:false, lang:'zh-CN'}];
        window.speechSynthesis.speak = () => ++window.remoteCalls;
    """)
    page.set_viewport_size({"width": 390, "height": 844})
    page.clock.install()
    page.context.set_offline(True)
    page.goto(portable.as_uri())
    page.get_by_text("自由探索", exact=False).click()
    page.get_by_role("button", name="一键体验演示").click(timeout=3000)
    demo = page.get_by_role("dialog")
    expect(demo.locator(".tour-live")).to_contain_text("两道影子")
    expect(demo.get_by_role("button", name="关闭旁白")).to_have_count(0)
    demo.get_by_role("button", name="忘词", exact=True).click()
    page.clock.run_for(8100)
    expect(demo.locator(".tour-response")).to_have_count(0)
    expect(demo.locator("mark")).to_contain_text("影子")
    track = demo.get_by_role("slider")
    box = track.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    position = track.input_value()
    page.clock.run_for(1100)
    expect(track).to_have_value(position)
    page.mouse.up()
    page.clock.run_for(1200)
    assert float(track.input_value()) > float(position)
    for seconds in [1, 15, 29, 39, 50, 60]:
        demo.get_by_role("slider").fill(str(seconds))
        assert demo.evaluate("e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight")
        if seconds < 60:
            assert demo.locator(".tour-slide img:visible").evaluate("i => i.naturalWidth === 640")
    expect(demo).to_contain_text("演示复盘")
    assert page.evaluate("remoteCalls") == 0
    assert requests == [portable.as_uri()]
    assert not errors
