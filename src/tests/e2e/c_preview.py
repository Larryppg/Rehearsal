"""Build into an isolated directory. Never replace the application served by FastAPI."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

import pytest


@pytest.fixture(scope="session")
def fixture_url(tmp_path_factory):
    web = Path(__file__).resolve().parents[2] / "apps/web"
    output = tmp_path_factory.mktemp("experience")
    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    subprocess.run([npm, "run", "build:fixtures", "--", "--outDir", str(output)], cwd=web,
                   check=True, timeout=120)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(output))) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join(5)


@pytest.fixture
def preview(page, fixture_url):
    page.goto(fixture_url)
    return page
