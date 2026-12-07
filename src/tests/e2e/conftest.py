import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def local_server(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env = dict(os.environ, APP_ENV="test", DATA_DIR=str(tmp_path), PUBLIC_ORIGIN=url,
               HOST_SECRET="integration-test-only-0123456789abcdef")
    with subprocess.Popen(
        [sys.executable, "src/scripts/run.py", "--port", str(port), "--host", "127.0.0.1"],
        cwd=ROOT, env=env,
    ) as process:
        try:
            for _ in range(100):
                if process.poll() is not None:
                    pytest.fail(f"Test server exited with {process.returncode}")
                try:
                    if httpx.get(f"{url}/api/v1/health", timeout=0.5).is_success:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.06)
            else:
                pytest.fail("Server did not become ready")
            yield url
        finally:
            process.terminate()
            process.wait(timeout=10)
