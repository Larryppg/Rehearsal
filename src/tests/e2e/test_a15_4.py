"""Run the standalone simulation without a server or network."""
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from playwright.sync_api import expect

FILES = Path(__file__).resolve().parents[3] / "product/roadshow"


def test_roadshow_offline(page, tmp_path):
    requests, errors = [], []
    page.on("request", lambda r: requests.append(r.url))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.context.set_offline(True)
    standalone = tmp_path / "双击演示.html"
    standalone.write_bytes((FILES / "Rehearsal.html").read_bytes())
    page.clock.install()
    page.goto(standalone.as_uri())
    for width, height in [(390, 844), (1280, 720)]:
        page.set_viewport_size({"width": width, "height": height})
        for step in range(7):
            expect(page.locator("#flag")).to_contain_text("SIMULATION")
            expect(page.locator("#stage")).to_have_attribute("data-step", str(step))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if width > 1000:
                assert page.evaluate("document.documentElement.scrollHeight <= innerHeight")
            if step == 4:
                expect(page.locator("#stage")).to_contain_text("4 / 5")
            if step == 5:
                expect(page.locator("#stage")).to_contain_text("5 / 5")
                expect(page.locator("#stage")).to_contain_text("02:10")
            page.keyboard.press("ArrowRight")
    page.keyboard.press("Home")
    for _ in range(4):
        page.locator("#next").click()
    page.locator("#reject").click()
    expect(page.locator("#stage")).to_contain_text("02:30")
    expect(page.locator("#stage")).to_contain_text("10:40")
    page.locator("#next").click()
    expect(page.locator("#stage")).to_contain_text("拒绝")
    page.keyboard.press("Home")
    page.locator("#play").click()
    page.clock.fast_forward(9500)
    expect(page.locator("#stage")).to_have_attribute("data-step", "1")
    page.locator("#play").click()
    page.clock.fast_forward(16000)
    expect(page.locator("#stage")).to_have_attribute("data-step", "1")
    page.locator("#play").click()
    for _ in range(90):
        page.clock.fast_forward(1000)
    expect(page.locator("#stage")).to_have_attribute("data-step", "6")
    expect(page.locator("#play")).to_contain_text("重播")
    page.locator("#notes").click()
    expect(page.locator("dialog[open]")).to_contain_text("40 秒")
    page.keyboard.press("Escape")
    page.locator("#sample").click()
    expect(page.locator("dialog[open] textarea")).to_have_value(
        (FILES / "script.txt").read_text(encoding="utf-8-sig").strip()
    )
    assert requests == [standalone.as_uri()]
    assert not errors


def test_roadshow_powerpoint():
    with ZipFile(FILES / "Rehearsal.pptx") as archive:
        assert archive.testzip() is None
        slides = [name for name in archive.namelist() if name.startswith("ppt/slides/slide")
                  and name.endswith(".xml")]
        assert len(slides) >= 5
        for n in range(1, len(slides) + 1):
            notes = ElementTree.fromstring(archive.read(f"ppt/notesSlides/notesSlide{n}.xml"))
            text = "".join(notes.itertext())
            assert "Notes" in text and "Sources" in text
            slide = ElementTree.fromstring(archive.read(f"ppt/slides/slide{n}.xml"))
            assert any("SIMULATION" in s for s in slide.itertext()) or n == 1
        assert all(b'TargetMode="External"' not in archive.read(part)
                   for part in archive.namelist() if part.endswith(".rels"))
