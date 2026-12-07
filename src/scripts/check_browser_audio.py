"""Test the real browser audio pipeline with licensed prerecorded PCM in a virtual microphone."""
import argparse
import json
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from unittest.mock import patch
import wave

import httpx
from playwright.sync_api import expect, sync_playwright

from local_test_server import local_server


def post(client: httpx.Client, path: str, value: dict) -> dict:
    response = client.post("/api/v1" + path, json=value)
    response.raise_for_status()
    return response.json()


def plan_for(client: httpx.Client, rows: list[dict]) -> dict:
    project = post(client, "/projects", {"title": "Public PCM technology check"})
    claims = [{"id": f"claim-{index}", "text": item["reference"], "mandatory": True, "weight": 1,
               "critical_tokens": [], "evidence_ref": None, "requires": []} for index, item in enumerate(rows)]
    segments = [{
        "id": f"segment-{index}", "order": index, "speaker_id": "reader", "slide_ids": [],
        "claim_ids": [claim["id"]],
        "variants": [{"id": f"script-{index}", "kind": "full", "status": "DRAFT", "transition": "",
                      "reviewed_by": None, "reviewed_at": None, "blocks": [{
                          "id": f"block-{index}", "text": claim["text"],
                          "claim_id": claim["id"], "units": {"en": 0, "zh": 0},
                      }]}],
    } for index, claim in enumerate(claims)]
    draft = post(client, "/projects/" + project["id"] + "/plans", {
        "id": "draft", "project_id": project["id"], "revision": 1, "total_ms": 180000, "language": "mixed",
        "status": "DRAFT", "claims": claims, "slides": [], "segments": segments, "handoffs": [],
        "members": [{"id": "reader", "display_name": "公开录音样本", "aliases": [], "target_ms": 180000, "min_ms": 0,
                     "pace_prior": {"en": 130, "zh": 220}, "comfortable_max": {"en": 149.5, "zh": 253}}],
    })
    plan = "/plans/" + draft["id"]
    post(client, plan + "/review", {"variant_ids": [part["variants"][0]["id"] for part in segments]})
    return post(client, plan + "/freeze", {"revision": draft["revision"]})


def join_audio(manifest: Path, selected: list[dict], target: Path) -> float:
    duration = 0
    with wave.open(str(target), "wb") as output:
        output.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        for row in selected:
            path = (manifest.parent / row["file"]).resolve()
            if not path.is_relative_to(manifest.parent.resolve()):
                raise ValueError("Audio file must be beside its manifest")
            with wave.open(str(path), "rb") as audio:
                assert (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 16000)
                duration += audio.getnframes() / 16000
                output.writeframesraw(audio.readframes(audio.getnframes()))
            output.writeframesraw(bytes(2 * 16000 * 2))
            duration += 2
        output.writeframesraw(bytes(5 * 16000 * 2))
    return duration


def browser_check(manifest: Path, report: Path) -> None:
    rows = json.loads(manifest.read_text(encoding="utf-8"))
    selected = [item for language in ("zh", "en") for item in
                [row for row in rows if row["language"] == language][:2]]
    if len(selected) != 4:
        raise ValueError("Provide at least two Mandarin and two English recordings")
    report.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="browser-pcm-", dir=report.parent) as temporary:
        directory = Path(temporary)
        media = directory / "input.wav"
        duration = join_audio(manifest, selected, media)
        secret = secrets.token_urlsafe(32)
        settings = {"HOST_SECRET": secret, "PUBLIC_ORIGIN": "", "APP_ENV": "test", "ASR_PROVIDER": "sherpa_onnx"}
        with (patch.dict(os.environ, settings), local_server(directory) as url,
              httpx.Client(base_url=url) as client, sync_playwright() as playwright):
            if client.get("/api/v1/health").json()["asr"] != "READY":
                raise RuntimeError("The pinned local ASR model is unavailable")
            host = post(client, "/auth/host", {"secret": secret})
            client.headers["Authorization"] = "Bearer " + host["token"]
            plan = plan_for(client, selected)
            room = post(client, "/sessions", {"plan_rev": plan["id"], "mode": "REHEARSAL",
                                              "source": "SIMULATION", "record_audio": False})
            path = "/sessions/" + room["session_id"]
            with playwright.chromium.launch(args=[
                "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                f"--use-file-for-fake-audio-capture={media.resolve()}",
            ]) as browser:
                context = browser.new_context(permissions=["microphone"])
                page = context.new_page()
                page.set_default_timeout(20000)
                page.goto(url + path + "/host")
                page.get_by_label("主持密钥").fill(secret)
                page.get_by_role("button", name="连接工作台").click()
                page.get_by_role("button", name="开始演讲").click()
                page.get_by_role("button", name="参与者已同意采音").click()
                page.get_by_role("button", name="开启麦克风").click()
                expect(page.get_by_text("本地识别中", exact=True)).to_be_visible(timeout=20000)
                page.get_by_role("button", name="启用自动跟稿").click()
                expect(page.get_by_role("heading", name="现场转录")).to_be_visible(timeout=20000)
                page.wait_for_timeout(int((duration + .8) * 1000))
                page.get_by_role("button", name="停止麦克风").click()
                page.wait_for_timeout(600)
                page.once("dialog", lambda dialog: dialog.accept())
                page.get_by_role("button", name="结束演讲").click()
                page.get_by_role("link", name="查看复盘").click()
                expect(page.get_by_role("heading", name="演讲复盘")).to_be_visible()
                expect(page.get_by_text("本次未保存录音")).to_be_visible()
            response = client.get("/api/v1" + path + "/replay")
            response.raise_for_status()
            bundle = response.json()
            finals = [event for event in bundle["events"] if event["type"] == "speech.final"]
            language_counts = {lang: sum(event["payload"]["chunk"]["language"] == lang for event in finals)
                               for lang in ("zh", "en", "mixed")}
            summary = {"audio_source": "PUBLIC_RECORDING", "session_source": bundle["source"],
                       "input": "Chromium virtual microphone", "clips": len(selected), "finals": len(finals),
                       "languages": language_counts, "gap_events": sum(event["type"] == "audio.gap" for event in bundle["events"]),
                       "covered_claim_events": sum(event["type"] == "coverage.changed"
                                                   and event["payload"]["record"]["status"] == "COVERED"
                                                   for event in bundle["events"]),
                       "recordings_saved": len(bundle["media"])}
    report.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if not language_counts["zh"] or not language_counts["en"] or summary["recordings_saved"]:
        raise SystemExit("Browser test did not confirm both languages without media retention")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    browser_check(args.manifest, args.report)
