from playwright.sync_api import expect


def test_workbench_can_author_review_freeze_and_open_room(page, local_server):
    page.goto(local_server)
    page.get_by_label("主持密钥").fill("integration-test-only-0123456789abcdef")
    page.get_by_role("button", name="连接工作台", exact=True).click()
    page.get_by_role("link", name="项目工作台").click()

    page.get_by_label("项目名称").fill("校园工作坊排练")
    with page.expect_response(lambda res: res.url.endswith("/api/v1/projects")
                              and res.request.method == "POST" and res.status == 201) as project_created:
        page.get_by_role("button", name="创建项目", exact=True).click()
    project_id = project_created.value.json()["id"]
    expect(page.get_by_role("heading", name="校园工作坊排练", exact=True)).to_be_visible()

    page.get_by_label("总时长（秒）").fill("120")
    page.get_by_label("成员 1 姓名", exact=True).fill("开场主持")
    page.get_by_label("成员 1 目标（秒）").fill("70")
    script = page.get_by_label("讲稿文本 1", exact=True)
    opening = "我们把一场排练分成两个段落，并留出交接时间。"
    script.fill(opening)
    page.get_by_role("button", name="保存草稿", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("预算的合计必须等于总时长")
    expect(script).to_have_value(opening)

    page.get_by_role("button", name="添加论点", exact=True).click()
    page.get_by_label("必讲", exact=True).check()
    page.get_by_role("button", name="添加成员", exact=True).click()
    page.get_by_label("成员 2 姓名", exact=True).fill("收尾主持")
    expect(page.get_by_label("成员 2 目标（秒）")).to_have_value("50")
    page.get_by_role("button", name="添加段落", exact=True).click()
    page.get_by_label("此段发言人").select_option(label="收尾主持")
    conclusion = "最后一段用来回顾分工，并确认下次排练的安排。"
    script.fill(conclusion)
    page.get_by_role("button", name="添加论点", exact=True).click()
    page.get_by_text("依赖和关键字词", exact=True).click()
    page.get_by_label(opening, exact=True).check()
    page.get_by_role("button", name="添加页", exact=True).click()
    page.get_by_label("公开页 1 标题").fill("排练安排")
    page.get_by_label("1 · 排练安排", exact=True).check()

    with page.expect_response(lambda res: res.url.endswith("/plans")
                              and res.request.method == "POST" and res.status == 201) as created:
        page.get_by_role("button", name="保存草稿", exact=True).click()
    draft = created.value.json()
    assert draft["claims"][1]["requires"] == [draft["claims"][0]["id"]]
    assert draft["segments"][1]["slide_ids"] == [draft["slides"][0]["id"]]
    expect(page.get_by_role("button", name="冻结版本", exact=True)).to_be_disabled()

    page.get_by_role("button", name="确认审核", exact=True).click()
    expect(page.get_by_text("已审核完整稿 1 / 2")).to_be_visible()
    page.get_by_role("button", name="第 1 段 开场主持", exact=True).click()
    page.get_by_role("button", name="确认审核", exact=True).click()
    expect(page.get_by_text("已审核完整稿 2 / 2")).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="冻结版本", exact=True).click()
    expect(page.get_by_role("status")).to_contain_text("版本已冻结")
    expect(script).to_be_disabled()
    with page.expect_response(lambda res: res.url.endswith("/api/v1/sessions")
                              and res.request.method == "POST" and res.status == 201):
        page.get_by_role("button", name="创建房间", exact=True).click()
    page.wait_for_url("**/sessions/*/host")
    room_id = page.url.split("/")[-2]
    access = page.evaluate("JSON.parse(sessionStorage.getItem('rehearsal.host')).token")
    room = page.request.get(local_server + "/api/v1/sessions/" + room_id + "/snapshot",
                            headers={"Authorization": "Bearer " + access}).json()
    assert room["phase"] == "READY"
    assert room["source"] == "REAL"
    assert room["record_audio"] is False
    assert room["session_id"] == room_id

    page.goto(local_server + "/projects/" + project_id)
    expect(page.get_by_role("heading", name="校园工作坊排练", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="以此稿创建新版本", exact=True)).to_be_visible()
    expect(script).to_have_value(opening)
