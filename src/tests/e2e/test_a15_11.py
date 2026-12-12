from pathlib import Path
import os
from playwright.sync_api import expect
from test_a16_3 import login
from test_a15_8 import click


def test_director_room(page, local_server):
    login(page, local_server)
    page.get_by_role("link", name="现场路演").click()
    click(page, "审核并进入总控")
    expect(page.get_by_text("演示总控",exact=True)).to_be_visible()
    click(page, "开始路演")
    click(page, "不用麦克风")
    click(page, "公开第 2 页")
    click(page, "提议缩短 15 秒")
    click(page, "主持确认")
    click(page, "讲者")
    expect(page.locator(".script-text")).to_contain_text("倒计时")
    click(page, "确认调整")
    expect(page.locator(".script-text")).not_to_contain_text("倒计时")
    expect(page.get_by_text("未采音 · 更改")).to_be_visible()
    click(page, "投影")
    expect(page.locator(".display-screen")).to_contain_text("谁能改稿")
    expect(page.locator(".display-screen")).not_to_contain_text("双方确认")
    click(page, "开场")
    expect(page.locator(".script-text")).to_contain_text("三个人")
    page.get_by_label("台上发言人").select_option(label="收尾")
    expect(page.get_by_text("收尾 · 本机音频")).to_be_visible()
    click(page, "收尾")
    expect(page.get_by_text("轮到你发言")).to_be_visible()
    click(page, "主持")
    expect(page.locator(".stage-result")).to_contain_text("已应用")


def capture(page, name):
    if os.getenv("DIRECTOR_CAPTURE"):
        folder = Path("docs/a15-11")
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=folder / (name + ".png"), full_page=True)


def test_shareable_html(page):
    path = Path("src/apps/web/dist/director.html").resolve()
    page.context.set_offline(True)
    page.set_viewport_size({"width": 1366, "height": 830})
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    page.goto(path.as_uri())
    click(page, "开始路演")
    click(page, "不用麦克风")
    click(page, "提议缩短 15 秒")
    click(page, "主持确认")
    capture(page, "all")
    page.get_by_role("navigation").get_by_text("B · 讲者", exact=False).click()
    click(page, "拒绝，保留原稿")
    click(page, "全场")
    click(page, "提议缩短 15 秒")
    click(page, "讲者确认")
    click(page, "主持确认")
    expect(page.locator("h1")).to_contain_text("双方已确认")
    click(page, "B 40s")
    expect(page.get_by_text("B · 讲者 · 本机音频")).to_be_visible()
    click(page, "投影")
    expect(page.locator(".projection")).not_to_contain_text("倒计时")
    click(page, "结束复盘")
    expect(page.locator("ol")).to_contain_text("已拒绝")
    expect(page.locator("ol")).to_contain_text("双方已确认")
    page.set_viewport_size({"width": 375, "height": 812})
    for tab in ["复盘", "全场", "B · 讲者", "主持", "投影"]:
        click(page, tab)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert requests == [path.as_uri()]


def test_device_handoff(playwright, local_server, browser_channel):
    browser = playwright.chromium.launch(channel=browser_channel, args=[
        "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    try:
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.add_init_script("""const open=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
          window.streams=[];
          navigator.mediaDevices.getUserMedia=async opts=>{const s=await open(opts);streams.push(s);return s}""")
        page.goto(local_server + "/director.html")
        click(page, "开始路演")
        keep = page.get_by_label("保留本机录音")
        expect(keep).not_to_be_checked()
        click(page, "同意并使用本机麦克风")
        expect(page.get_by_text("仅测音量")).to_be_visible()
        click(page, "B · 讲者")
        expect(page.get_by_text("仅测音量")).to_be_visible()
        click(page, "B 55s")
        assert page.evaluate("streams.every(s=>!s.active)")
        expect(page.locator(".device-audio details")).to_have_count(0)
        keep.check()
        click(page, "同意并使用本机麦克风")
        expect(page.get_by_text("本机录音中")).to_be_visible()
        page.wait_for_timeout(600)
        click(page, "C 30s")
        expect(keep).not_to_be_checked()
        assert page.evaluate("streams.length===2 && streams.every(s=>!s.active)")
        page.locator(".device-audio summary").click()
        with page.expect_download() as download:
            page.locator(".device-audio a").click()
        assert download.value.path().stat().st_size > 0
        click(page, "移除")
        expect(page.locator(".device-audio details")).to_have_count(0)
        capture(page, "phone")
    finally:
        browser.close()


def test_member_switch_and_remote_handoff(playwright, page, local_server, browser_channel):
    import httpx
    from test_a16 import create_room
    room, access, path = create_room(local_server)
    browser = playwright.chromium.launch(channel=browser_channel, args=[
        "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    try:
        peer = browser.new_page()
        peer.add_init_script("""const open=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
          navigator.mediaDevices.getUserMedia=async opts=>window.inputStream=await open(opts)""")
        with httpx.Client(base_url=local_server, headers={"Authorization":"Bearer "+access["token"]}) as client:
            codes = [client.post(path+"/invites", json={"role":"MEMBER","member_id":m}).json()["code"]
                     for m in ("a", "b")]
        peer.goto(local_server + "/join#room=" + room["session_id"] + "&code=" + codes[0])
        click(peer, "加入房间")
        login(page, local_server + path.removeprefix("/api/v1") + "/host")
        click(page, "开始演讲")
        click(peer, "同意并使用本机麦克风")
        expect(peer.get_by_text("仅测音量")).to_be_visible()
        page.get_by_label("当前发言人").select_option("b")
        peer.wait_for_function("!window.inputStream.active", timeout=4000)
        click(peer, "切换角色")
        peer.get_by_label("新角色邀请码").fill(codes[1])
        click(peer, "加入并切换")
        expect(peer.get_by_text("讲者席 2 · 本机音频")).to_be_visible()
        expect(peer.get_by_label("保留本机录音")).not_to_be_checked()
        click(peer, "切换角色")
        click(peer, "讲者席 1")
        expect(peer.get_by_text("申请发言")).to_be_visible()
        expect(peer.get_by_text("同意并使用本机麦克风")).to_have_count(0)
    finally:
        browser.close()
