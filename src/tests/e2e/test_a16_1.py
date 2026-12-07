import httpx
from playwright.sync_api import expect

from test_a16 import create_room


def test_member_reconnects_after_ten_second_transport_loss(browser, local_server):
    state, access, path = create_room(local_server)
    headers = {"Authorization": "Bearer " + access["token"]}
    room = state["session_id"]
    with httpx.Client(base_url=local_server) as client, browser.new_context() as context:
        invitation = client.post(path + "/invites", headers=headers, json={"role": "MEMBER", "member_id": "b"}).json()
        page = context.new_page()
        links = []
        blocked = [False]

        def transport(route):
            links.append(route)
            if blocked[0]:
                route.close(code=1001, reason="test connection loss")
            else:
                route.connect_to_server()

        page.route_web_socket("**/ws", transport)
        page.goto(local_server + f"/join#room={room}&code={invitation['code']}")
        page.get_by_role("button", name="加入房间").click()
        expect(page.get_by_text("已同步", exact=True)).to_be_visible()
        blocked[0] = True
        links[-1].close(code=1001, reason="test connection loss")
        expect(page.get_by_text("离线估计", exact=True)).to_be_visible()
        result = client.post(path + "/commands", headers=headers, json={
            "command_id": "test-start", "actor_id": access["actor_id"], "session_id": room,
            "expected_state_rev": state["state_rev"], "action": "session.start",
            "payload": {"speaker_id": "b", "segment_id": "s2"},
        })
        assert result.is_success
        page.wait_for_timeout(10000)
        blocked[0] = False
        expect(page.get_by_text("已同步", exact=True)).to_be_visible(timeout=10000)
        expect(page.get_by_text("轮到你发言", exact=True)).to_be_visible()
        expect(page.get_by_role("heading", name="当前段落")).to_be_visible()
