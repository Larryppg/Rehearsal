"""Serve a real local ASGI application for browser and audio checks."""
from contextlib import contextmanager
from pathlib import Path
import socket
import sys
from threading import Thread
from time import monotonic, sleep

import uvicorn

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src/apps/server"), str(ROOT)]
from rehearsal.main import create_app


@contextmanager
def local_server(directory: Path):
    app = create_app(data_path=directory / "rehearsal.sqlite")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        engine = uvicorn.Server(uvicorn.Config(
            app, host="127.0.0.1", port=port, access_log=False,
            log_level="warning", ws_max_size=65536, ws_max_queue=20,
        ))
        runner = Thread(target=engine.run, kwargs={"sockets": [listener]}, daemon=True)
        runner.start()
        try:
            deadline = monotonic() + 10
            while not engine.started and runner.is_alive() and monotonic() < deadline:
                sleep(.04)
            if not engine.started:
                raise RuntimeError("Local test server did not start")
            yield f"http://127.0.0.1:{port}"
        finally:
            engine.should_exit = True
            runner.join(10)
            if runner.is_alive():
                raise RuntimeError("Local test server did not shut down")
