"""Local Rehearsal service and shared Python packages."""
from pathlib import Path
import sys

PACKAGES = Path(__file__).resolve().parents[3] / "packages"
for component in ("session-core", "script-compiler", "providers", "scheduler"):
    path = str(PACKAGES / component)
    if path not in sys.path:
        sys.path.append(path)
