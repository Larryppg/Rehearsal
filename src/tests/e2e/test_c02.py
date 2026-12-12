from playwright.sync_api import expect

from c_preview import fixture_url, preview


def test_c02_member_receives_only_their_own_data(preview):
    expect(preview.get_by_role("heading", name="当前段落")).to_be_visible()
    expect(preview.get_by_text("The system keeps mandatory claims intact.")).to_be_visible()
    expect(preview.get_by_text("已讲 1 / 2 个论点")).to_be_visible()
    expect(preview.get_by_text("成员 B")).to_have_count(0)
    expect(preview.get_by_role("button", name="确认调整")).to_have_count(0)
    expect(preview.get_by_role("button", name="主持确认")).to_have_count(0)


def test_c02_host_and_display_views_are_separate(preview):
    preview.get_by_role("button", name="主持", exact=True).click()
    expect(preview.get_by_role("heading", name="团队计时")).to_be_visible()
    expect(preview.get_by_text("成员 B", exact=False).first).to_be_visible()
    preview.get_by_role("button", name="投影", exact=True).click()
    expect(preview.get_by_role("heading", name="Part 1")).to_be_visible()
    for private in ("成员 B", "预算", "mandatory claims", "主持确认"):
        assert private not in preview.locator("main").inner_text()


def test_c02_preview_never_sends_commands_and_blocks_stale_votes(preview):
    calls = []
    preview.on("request", lambda request: calls.append(request.url))
    button = preview.get_by_role("button", name="确认调整")
    mode = preview.get_by_label("预览状态")
    mode.select_option(label="待确认")
    button.click()
    expect(preview.get_by_text("proposal.approve", exact=False)).to_be_visible()
    for label in ("过期提案", "离线"):
        mode.select_option(label=label)
        expect(button).to_be_disabled()
        expect(preview.get_by_role("button", name="拒绝")).to_be_disabled()
    assert calls == []
