import os
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from playwright.sync_api import expect
from test_a15_4 import FILES


def test_shared_pitch(page):
    rule = "预约开始后 10 分钟内未签到，系统会自动释放座位。"
    conclusion = "我们建议先在一间自习室试点，用座位实际使用率检验效果。"
    script = (FILES / "script.txt").read_text(encoding="utf-8-sig")
    assert rule in script and conclusion in script
    with ZipFile(FILES / "Rehearsal.pptx") as archive:
        def read(part, n):
            return "".join(ElementTree.fromstring(archive.read(f"ppt/{part}s/{part}{n}.xml")).itertext())
        slides = [read("slide", n) for n in range(1, 8)]
        assert all("SIMULATION" in s for s in slides)
        assert "10:40" in slides[1] and "黑客松" in slides[1]
        assert all(t in slides[2] for t in ("02:30", "03:00", "02:00", "03:10", "02:10", "02:45", "01:55"))
        assert rule in slides[3] and "三层楼" in slides[3]
        assert "10:00" in slides[4] and "4 / 5" in slides[4]
        assert "09:58" in slides[5] and conclusion in read("notesSlide", 6)
        assert "合成" in slides[6] and "script-audio.txt" in read("notesSlide", 7)
    page.context.set_offline(True)
    page.goto((FILES / "Rehearsal.html").as_uri())
    for width, height in [(1280, 720), (390, 844)]:
        page.set_viewport_size({"width": width, "height": height})
        page.keyboard.press("Home")
        for step in range(7):
            stage = page.locator("#stage")
            if step == 3:
                expect(stage).to_contain_text(rule)
                expect(stage).to_contain_text("三层楼")
            if step == 6:
                expect(stage).to_contain_text(conclusion)
                expect(stage).to_contain_text("09:58")
                if os.getenv("UX_CAPTURE"):
                    root = Path("docs/a15-9")
                    root.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=root / f"result-{width}.png", full_page=True, animations="disabled")
            page.keyboard.press("ArrowRight")
