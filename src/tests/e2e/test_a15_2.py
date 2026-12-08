from playwright.sync_api import expect

from test_a16 import HOST_SECRET


def test_quick_rehearsal_starts_on_one_click_and_replays_without_mic(page, local_server):
    page.add_init_script("""
        if (sessionStorage.getItem('micAttempts') === null) sessionStorage.setItem('micAttempts', '0');
        navigator.mediaDevices.getUserMedia = () => {
            const attempts = Number(sessionStorage.getItem('micAttempts'));
            sessionStorage.setItem('micAttempts', String(attempts + 1));
            return Promise.reject(new DOMException('Missing test microphone', 'NotFoundError'));
        };
    """)
    page.goto(local_server)
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()
    expect(page.get_by_role("heading", name="快速试讲")).to_be_visible()

    script = "各位好，今天介绍新的排练流程。\n\n这是第二行原稿。"
    page.get_by_label("讲稿").fill(script)
    page.get_by_role("button", name="开始试讲").click()
    expect(page.get_by_role("heading", name="快速试讲")).to_be_visible()
    page.wait_for_url("**/sessions/*/quick")
    expect(page.get_by_role("heading", name="试讲计时")).to_be_visible()
    expect(page.get_by_text("当前仅计时", exact=True)).to_be_visible()
    assert page.locator(".script-block").text_content() == script
    expect(page.get_by_label("演讲已用时间")).not_to_have_text("00:00")
    assert page.evaluate("sessionStorage.getItem('micAttempts')") == "0"

    page.get_by_role("button", name="我同意使用麦克风").click()
    expect(page.get_by_role("button", name="开启麦克风")).to_be_enabled()
    assert page.evaluate("sessionStorage.getItem('micAttempts')") == "0"
    page.get_by_role("button", name="开启麦克风").click()
    expect(page.get_by_role("alert")).to_contain_text("未检测到可用麦克风")
    expect(page.get_by_text("当前仅计时", exact=True)).to_be_visible()
    expect(page.get_by_text("已在听", exact=True)).to_have_count(0)
    assert page.evaluate("sessionStorage.getItem('micAttempts')") == "1"

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="结束试讲").click()
    page.get_by_role("link", name="查看复盘").click()
    expect(page.get_by_role("heading", name="演讲复盘")).to_be_visible()
    expect(page.get_by_text("本次未保存录音")).to_be_visible()
