import json
import os
from pathlib import Path

import httpx
from playwright.sync_api import expect

from test_a16 import HOST_SECRET, create_room


def login(page, url):
    page.goto(url)
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()


def test_team_sample(page, browser, local_server):
    page.set_viewport_size({"width": 1280, "height": 720})
    login(page, local_server)
    sample = page.get_by_role("button", name="填入示例")
    sample.click(timeout=3000)
    script = page.get_by_label("讲稿", exact=True)
    assert "四十秒" in script.input_value()
    script.fill("我的草稿")
    expect(sample).to_be_disabled()
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.get_by_role("link", name="打开团队工作台").click()
    expect(script).to_have_value("我的草稿")
    script.fill("")
    page.get_by_role("link", name="打开团队工作台").click()
    page.get_by_role("button", name="新建四人示例").click()
    with page.expect_response(lambda r: r.url.endswith("/plans") and r.request.method == "POST") as response:
        page.get_by_role("button", name="保存草稿").click()
    assert response.value.ok, response.value.text()
    draft = response.value.json()
    assert sum(m["target_ms"] for m in draft["members"]) == draft["total_ms"] == 600000
    variants = [v for s in draft["segments"] for v in s["variants"]]
    assert len(variants) == 7 and all(v["status"] == "DRAFT" for v in variants)
    assert draft["claims"][1]["mandatory"] and "未签到" in draft["claims"][1]["text"]
    assert draft["claims"][1]["id"] in draft["claims"][2]["requires"]
    for i, segment in enumerate(draft["segments"]):
        page.locator(".wb-segment").nth(i).click()
        for j, _ in enumerate(segment["variants"]):
            page.locator(".wb-variant").nth(j).click()
            with page.expect_response("**/review") as review:
                page.get_by_role("button", name="确认审核").click()
            assert review.value.ok, review.value.text()
            expect(page.get_by_text("所选稿件已审核。")).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="冻结版本").click()
    page.get_by_role("button", name="创建房间").click()
    expect(page.get_by_text("3 段有已审核备选稿", exact=False).first).to_be_visible()
    page.get_by_text("核对必讲与前置论点", exact=False).click()
    expect(page.get_by_text("依赖「预约开始后", exact=False).last).to_be_visible()
    page.get_by_text("核对必讲与前置论点", exact=False).click()
    page.get_by_text("邀请成员或投影", exact=True).click()
    page.get_by_label("邀请角色").select_option(label="B · 方案")
    page.get_by_role("button", name="生成一次性邀请").click()
    link = page.get_by_label("邀请链接").input_value()
    page.get_by_text("邀请成员或投影", exact=True).click()
    with browser.new_context(viewport={"width": 390, "height": 844}) as context:
        peer = context.new_page()
        peer.goto(link)
        peer.get_by_role("button", name="加入房间").click()
        expect(peer.get_by_text("已同步", exact=True)).to_be_visible()
        page.get_by_role("button", name="开始演讲").click()
        page.get_by_text("手动调整预算", exact=True).click()
        page.get_by_label("第 2 段 · B · 方案").select_option(label="精简稿", timeout=3000)
        page.get_by_label("B · 方案（秒）").fill("130")
        page.get_by_role("button", name="提交预算提案").click()
        expect(peer.locator(".script-change")).to_contain_text("10 分钟内未签到")
        expect(peer.locator("del")).to_contain_text("小林")
        expect(peer.locator("body")).not_to_contain_text("常用座位收藏")
        expect(peer.get_by_role("button", name="确认调整")).to_be_in_viewport()
        page.evaluate("scrollTo(0, 0)")
        expect(page.get_by_role("button", name="主持确认")).to_be_in_viewport()
        if os.getenv("A16_CAPTURE_SAMPLE") == "1":
            out = Path(__file__).resolve().parents[3] / "docs/a16-3"
            page.screenshot(path=out / "host.png")
            peer.screenshot(path=out / "member.png")
        peer.get_by_role("button", name="确认调整").click()
        expect(peer.locator(".script-text")).to_contain_text("小林")
        expect(peer.get_by_text("等待其他人确认，继续用原稿")).to_be_visible()
        page.get_by_role("button", name="主持确认").click()
        expect(peer.locator(".script-text")).not_to_contain_text("小林")
        expect(peer.locator(".script-text")).to_contain_text("10 分钟内未签到")


def test_host_brief(page, local_server):
    room, _, path = create_room(local_server)
    login(page, local_server + path.removeprefix("/api/v1") + "/host")
    expect(page.get_by_text("开场检查", exact=True)).to_be_visible(timeout=3000)
    page.get_by_role("button", name="开始演讲").click()
    expect(page.get_by_text("现行预算", exact=True)).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="结束演讲").click()
    page.get_by_role("link", name="查看复盘").click()
    expect(page.get_by_text("下一轮建议", exact=True)).to_be_visible()
    expect(page.get_by_role("link", name="回到工作台再练")).to_be_visible()


def test_mobile_script_diff_simulated_frames(page, local_server):
    """Synthetic member-only WebSocket frames, no actual command or recognition."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.add_init_script("""sessionStorage.setItem('rehearsal.room.demo', JSON.stringify({
        role: 'MEMBER', expires_at: '2099-01-01T00:00:00Z', token: 'fixture'
    }))""")
    rule = {"id": "rule", "text": "预约开始后 10 分钟内未签到，系统会自动释放座位。", "claim_id": "r"}
    story = {"id": "story", "text": "小林跑了三层楼。", "claim_id": None}
    segment = {"id": "b", "order": 1, "variants": [
        {"id": "full", "blocks": [story, rule]}, {"id": "short", "blocks": [rule]},
    ]}
    proposal = {"id": "p", "status": "PENDING", "own_budget_ms": 130000, "own_ack": False,
                "basis_state_rev": 1, "expires_ms": 30000, "own_selected_variants": {"b": "short"}}
    view = {"phase": "RUNNING", "source": "SIMULATION", "seq": 1, "state_rev": 1, "elapsed_ms": 0,
            "member_id": "b", "active_speaker": "a", "own_segments": [segment], "entry_eta_ms": None,
            "own_selected_variants": {"b": "full"}, "budget_ms": 150000, "used_ms": 0, "proposal": proposal}
    channels = []

    def connect(ws):
        channels.append(ws)
        ws.on_message(lambda _: ws.send(json.dumps({"kind": "snapshot", "view": view})))

    page.route_web_socket("**/ws", connect)
    page.goto(local_server + "/sessions/demo/member")
    expect(page.locator(".script-change")).to_contain_text("保留论点 · 预约开始后")
    expect(page.locator("del")).to_have_text(story["text"])
    page.add_style_tag(content="html{font-size:125%}")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    proposal["own_ack"] = True
    view["seq"] += 1
    channels[0].send(json.dumps({"kind": "view.updated", "view": view}))
    expect(page.get_by_role("button", name="已确认")).to_be_disabled()
    expect(page.get_by_text("等待其他人确认，继续用原稿")).to_be_visible()
    expect(page.locator(".script-text")).to_contain_text(story["text"])
    proposal["expires_ms"] = 0
    view["seq"] += 1
    channels[0].send(json.dumps({"kind": "view.updated", "view": view}))
    expect(page.get_by_role("button", name="拒绝")).to_be_disabled()


def test_last_member_rejects_budget(page, browser, local_server):
    room, host, path = create_room(local_server)
    login(page, local_server + path.removeprefix("/api/v1") + "/host")
    with httpx.Client(base_url=local_server, headers={"Authorization": "Bearer " + host["token"]}) as client:
        with browser.new_context() as context:
            peers = []
            for member in ("b", "c"):
                invitation = client.post(path + "/invites", json={"role": "MEMBER", "member_id": member}).json()
                peer = context.new_page()
                peer.goto(local_server + "/join#room=" + room["session_id"] + "&code=" + invitation["code"])
                peer.get_by_role("button", name="加入房间").click()
                expect(peer.get_by_text("已同步", exact=True)).to_be_visible()
                peers.append(peer)
            page.get_by_text("手动调整预算", exact=True).click()
            members = client.get("/api/v1/plans/" + room["plan_rev"]).json()["members"]
            for member, seconds in zip(members[1:3], ["151", "179"]):
                page.get_by_label(member["display_name"] + "（秒）").fill(seconds)
            page.get_by_role("button", name="提交预算提案").click()
            expect(page.locator(".brief-row")).to_have_count(2)
            page.get_by_role("button", name="主持确认").click()
            peers[0].get_by_role("button", name="确认调整").click()
            expect(page.locator(".brief-head")).to_contain_text("2 / 3")
            peers[1].get_by_role("button", name="拒绝").click()
            expect(page.get_by_text("提案被拒绝", exact=True)).to_be_visible()
            unchanged = client.get(path + "/snapshot").json()
            assert unchanged["budget_ms"] == room["budget_ms"]
            assert unchanged["selected_variants"] == room["selected_variants"]


def test_same_version_comparison(page, request, monkeypatch):
    monkeypatch.setenv("ENABLE_C_COMPARISON", "true")
    server = request.getfixturevalue("local_server")
    first, auth, path = create_room(server)
    login(page, server + path.removeprefix("/api/v1") + "/host")
    for index in range(2):
        if index:
            with httpx.Client(base_url=server, headers={"Authorization": "Bearer " + auth["token"]}) as client:
                other = client.post("/api/v1/sessions", json={
                    "plan_rev": first["plan_rev"], "mode": "REHEARSAL", "source": "SIMULATION", "record_audio": False,
                }).json()
            page.goto(server + "/sessions/" + other["session_id"] + "/host")
        page.get_by_role("button", name="开始演讲").click()
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="结束演讲").click()
        page.get_by_role("link", name="查看复盘").click()
        expect(page.get_by_role("heading", name="跨轮对比")).to_be_visible()
        if not index:
            expect(page.get_by_text("暂无同项目", exact=False)).to_be_visible()
    choice = page.get_by_label("选择对照轮")
    expect(choice).to_contain_text("同版 · 超时 00:00 · 必讲待核对")
    choice.select_option(first["session_id"])
    expect(page.get_by_text("项差异或待核对", exact=False)).to_be_visible()
