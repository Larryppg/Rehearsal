from io import BytesIO
from uuid import uuid4
import wave

from playwright.sync_api import expect

from rehearsal import audio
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


def test_quick_rehearsal_retries_audio_file_and_flushes_its_tail(page, request, monkeypatch):
    pcm = bytearray()

    class Probe:
        def __init__(self, directory, threads, session_offset):
            self.origin = session_offset

        def start(self, source_id, epoch):
            self.source_id, self.epoch = source_id, epoch

        def accept(self, frame, offset):
            assert offset * 2 == len(pcm)
            pcm.extend(frame)
            return []

        def flush(self):
            return [{"chunk_id": uuid4().hex, "source_id": self.source_id, "epoch": self.epoch,
                     "start_ms": self.origin, "end_ms": self.origin + len(pcm) // 32,
                     "text": "文件测试转录", "language": "zh", "kind": "final", "confidence": None,
                     "active_speech_ms": 0}]

        def close(self):
            pass

    monkeypatch.setenv("ASR_PROVIDER", "sherpa_onnx")
    monkeypatch.setitem(audio.LOCAL_PROVIDERS, "sherpa_onnx", Probe)
    monkeypatch.setattr(audio.Audio, "healthy", lambda _: True)
    local_server = request.getfixturevalue("local_server")
    page.add_init_script("""
        window.micRequested = false;
        navigator.mediaDevices.getUserMedia = () => {
            window.micRequested = true;
            return Promise.reject(new Error('This test must use a file.'));
        };
    """)
    page.goto(local_server)
    page.get_by_label("主持密钥").fill(HOST_SECRET)
    page.get_by_role("button", name="连接工作台").click()
    page.get_by_label("讲稿").fill("用文件测试这一段。")
    page.get_by_role("button", name="开始试讲").click()
    page.wait_for_url("**/sessions/*/quick")

    chooser = page.get_by_label("测试音频文件")
    chooser.set_input_files({"name": "broken.wav", "mimeType": "audio/wav", "buffer": b"bad data"})
    start = page.get_by_role("button", name="开始识别文件")
    expect(start).to_have_count(0)
    page.get_by_role("button", name="我同意处理所选音频").click()
    start.click()
    expect(page.get_by_role("alert")).to_contain_text("无法读取这段音频")
    expect(start).to_be_enabled()

    # An audio file shorter than one PCM packet must still reach the provider.
    tone = b"\x00\x10" * 1200
    wav = BytesIO()
    with wave.open(wav, "wb") as output:
        output.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        output.writeframes(tone)
    chooser.set_input_files({"name": "short.wav", "mimeType": "audio/wav", "buffer": wav.getvalue()})
    start.click()
    expect(page.get_by_text("文件识别已结束", exact=False)).to_be_visible()
    expect(page.get_by_text("文件测试转录", exact=True)).to_be_visible()
    assert pcm.count(b"\x00\x10") == 1200
    assert not page.evaluate("window.micRequested")

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="结束试讲").click()
    page.get_by_role("link", name="查看复盘").click()
    expect(page.get_by_text("测试音频文件 · 文件测试转录")).to_be_visible()
    expect(page.get_by_text("本次未保存录音")).to_be_visible()
