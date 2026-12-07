"""Download the pinned public CPU model and check each file before installation."""
import argparse
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/packages/providers"))
from rehearsal_speech import FILES, REPOSITORY, REVISION, verified


def download_model(directory: Path, verify_only: bool = False) -> None:
    if not verify_only:
        directory.mkdir(parents=True, exist_ok=True)
    for name, (size, checksum) in FILES.items():
        destination = directory / name
        if not verified(destination, size, checksum):
            if verify_only:
                raise ValueError(f"{name}: missing or invalid")
            request = Request(f"https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/{name}",
                              headers={"User-Agent": "Rehearsal/1 model setup"})
            staging = None
            try:
                with NamedTemporaryFile(dir=directory, suffix=".partial", delete=False) as output:
                    staging = Path(output.name)
                    with urlopen(request, timeout=40) as source:
                        remaining = size
                        while remaining:
                            block = source.read(min(remaining, 1024 * 1024))
                            if not block:
                                break
                            output.write(block)
                            remaining -= len(block)
                        if source.read(1):
                            raise ValueError(f"{name}: unexpected length")
                if not verified(staging, size, checksum):
                    raise ValueError(f"{name}: file integrity check failed")
                staging.replace(destination)
            finally:
                if staging is not None:
                    staging.unlink(missing_ok=True)
        print(f"OK {name} {checksum}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=ROOT / "models/zipformer-zh-en")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    try:
        download_model(args.directory, args.verify_only)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Model setup failed: {exc}\n")
