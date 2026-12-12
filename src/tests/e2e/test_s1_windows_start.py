import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sys
from urllib.parse import urlsplit

from playwright.sync_api import Error, expect
import pytest


ROOT = Path(__file__).resolve().parents[3]
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows launcher")


def open_launch_link(page, target):
    try:
        page.goto(target)
    except Error:
        pytest.fail("The browser could not open the local launch link.", pytrace=False)


def assert_fragment_cleared(page):
    if urlsplit(page.url).fragment:
        pytest.fail("The one-time launch link remained in the address bar.", pytrace=False)


@pytest.fixture
def isolated_launcher(tmp_path, monkeypatch):
    checkout = tmp_path / "checkout"
    scripts = checkout / "src/scripts"
    scripts.mkdir(parents=True)
    for name in ("run.py", "windows_launcher.py"):
        shutil.copy2(ROOT / "src/scripts" / name, scripts / name)
    ignore_cache = shutil.ignore_patterns("__pycache__")
    shutil.copytree(ROOT / "src/apps/server/rehearsal", checkout / "src/apps/server/rehearsal", ignore=ignore_cache)
    shutil.copytree(ROOT / "src/packages", checkout / "src/packages", ignore=ignore_cache)
    dist = Path(os.getenv("REHEARSAL_S1_WEB_DIST", str(ROOT / "src/apps/web/dist")))
    shutil.copytree(dist, checkout / "src/apps/web/dist")

    monkeypatch.syspath_prepend(str(scripts))
    monkeypatch.delitem(sys.modules, "run", raising=False)
    spec = importlib.util.spec_from_file_location("s1_windows_launcher", scripts / "windows_launcher.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    monkeypatch.setattr(launcher, "VENV_PYTHON", Path(sys.executable))
    monkeypatch.setattr(launcher, "prepare_dependencies", lambda: None)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DATA_DIR", str(checkout / "data/test"))
    monkeypatch.setenv("ASR_PROVIDER", "none")
    monkeypatch.setenv("HOST_SECRET", secrets.token_urlsafe(32))
    monkeypatch.delenv("PUBLIC_ORIGIN", raising=False)
    for flag in ("ENABLE_C_ENHANCED_CONSOLE", "ENABLE_C_REPLAY_STUDIO", "ENABLE_C_COMPARISON"):
        monkeypatch.setenv(flag, "false")

    opened = []
    monkeypatch.setattr(os, "startfile", opened.append)
    launcher.RUNTIME.mkdir(parents=True)
    try:
        yield launcher, opened
    finally:
        launcher.stop()


def test_windows_start_opens_quick_rehearsal_on_first_and_repeat_launch(
    isolated_launcher, page, browser, monkeypatch, capsys,
):
    launcher, opened = isolated_launcher
    with socket.socket() as occupied:
        occupied.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        occupied.bind(("127.0.0.1", 0))
        occupied.listen()
        with pytest.raises(RuntimeError, match="端口 .* 已被占用"):
            launcher.start(occupied.getsockname()[1])
        assert not opened
        assert not launcher.server_running()

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    monkeypatch.setenv("APP_PORT", str(port))
    base = f"http://127.0.0.1:{port}/"
    launcher.start(None)
    instance = launcher.read_instance()
    assert instance["port"] == port
    if len(opened) != 1 or not opened[0].startswith(base + "#launch="):
        pytest.fail("The launcher did not hand off a link for its current instance.", pytrace=False)

    open_launch_link(page, opened[0])
    expect(page.get_by_role("heading", name="快速试讲")).to_be_visible()
    assert_fragment_cleared(page)
    page.reload()
    expect(page.get_by_role("heading", name="快速试讲")).to_be_visible()

    page.get_by_label("讲稿").fill("这是隔离启动回归的试讲讲稿。")
    page.get_by_role("button", name="开始试讲").click()
    page.wait_for_url("**/sessions/*/quick")
    expect(page.get_by_role("heading", name="试讲计时")).to_be_visible()
    access = page.evaluate("JSON.parse(sessionStorage.getItem('rehearsal.host'))")
    room = page.url.split("/")[-2]
    snapshot = page.request.get(
        base + f"api/v1/sessions/{room}/snapshot", headers={"Authorization": "Bearer " + access["token"]},
    ).json()
    assert snapshot["phase"] == "RUNNING"
    assert not snapshot["audio_consent"] and not snapshot["record_audio"]

    page.get_by_role("button", name="退出主持").click()
    expect(page.get_by_role("heading", name="主持登录")).to_be_visible()
    assert page.request.get(
        base + "api/v1/projects", headers={"Authorization": "Bearer " + access["token"]},
    ).status == 401
    page.reload()
    expect(page.get_by_role("heading", name="主持登录")).to_be_visible()
    page.go_back()
    expect(page.get_by_role("heading", name="主持登录")).to_be_visible()

    with browser.new_context() as fresh:
        visitor = fresh.new_page()
        visitor.goto(base)
        expect(visitor.get_by_role("heading", name="主持登录")).to_be_visible()
        expect(visitor.get_by_role("link", name="加入房间")).to_be_visible()
        open_launch_link(visitor, opened[0])
        expect(visitor.get_by_role("status")).to_contain_text("启动链接已失效")
        expect(visitor.get_by_role("heading", name="主持登录")).to_be_visible()
        assert_fragment_cleared(visitor)

        launcher.start(None)
        assert launcher.read_instance() == instance
        if len(opened) != 2 or opened[0] == opened[1]:
            pytest.fail("Repeated startup did not hand off a fresh link.", pytrace=False)
        # A fresh document is normally created by Windows opening the launcher URL in a tab.
        new_tab = fresh.new_page()
        open_launch_link(new_tab, opened[1])
        expect(new_tab.get_by_role("heading", name="快速试讲")).to_be_visible()
        assert_fragment_cleared(new_tab)

    logs = capsys.readouterr().out + launcher.LOG.read_text(encoding="utf-8")
    if "#launch=" in logs or "#launch=" in json.dumps(instance):
        pytest.fail("The launcher persisted its one-time link.", pytrace=False)
