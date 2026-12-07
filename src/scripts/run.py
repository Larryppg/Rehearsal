"""Run one Rehearsal server from the workspace."""
import argparse
import os
import sys
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key.isidentifier():
                os.environ.setdefault(key, value.strip().strip('"').strip("'"))

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.getenv("APP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=os.getenv("APP_PORT", "8000"))
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "src" / "apps" / "server"))
    os.chdir(ROOT)
    uvicorn.run("rehearsal.main:create_app", host=args.host, port=args.port, factory=True,
                workers=1, access_log=False, ws_max_size=65536, ws_max_queue=20)


if __name__ == "__main__":
    main()
