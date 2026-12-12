from playwright.sync_api import expect

from c_preview import fixture_url, preview


def test_c04_script_diff_links_to_evidence_and_does_not_invent_duration(preview):
    preview.get_by_role("button", name="排练对比").click()
    row = preview.locator("tr", has=preview.locator("td > strong", has_text="c2 ·"))
    expect(row).to_contain_text("新增覆盖")
    expect(row).to_contain_text("证据时长 未知")
    expect(row).to_contain_text("证据时长 3.5 秒")
    expect(preview.locator("tr", has=preview.locator("td > strong", has_text="c1 ·"))).to_contain_text("重复增加")
    row.get_by_role("button", name="本轮 · chunk2").click()
    expect(preview.locator("#xp-compare-evidence")).to_contain_text("We also describe a historical example.")
    expect(preview.locator("#xp-compare-evidence")).to_be_focused()


def test_c04_unmatched_claims_require_explicit_mapping(preview):
    preview.get_by_role("button", name="排练对比").click()
    preview.get_by_role("button", name="切换未对应版本").click()
    row = preview.locator("tr", has=preview.locator("td > strong", has_text="c7 ·"))
    expect(row).to_contain_text("未知")
    expect(preview.locator("tr", has=preview.locator("td > strong", has_text="c2 ·"))).to_contain_text("未对应")
    preview.get_by_label("对应论点 c7").select_option("id-c2")
    expect(row).to_contain_text("新增覆盖")
    expect(row).to_contain_text("c2 ·")
    expect(preview.get_by_label("对应论点 c1").locator("option[value=id-c2]")).to_be_disabled()
