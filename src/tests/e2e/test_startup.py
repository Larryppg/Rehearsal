from playwright.sync_api import expect


def test_web_connects_to_the_server(page, local_server):
    page.goto(local_server)
    expect(page.get_by_role("heading", name="Rehearsal")).to_be_visible()
