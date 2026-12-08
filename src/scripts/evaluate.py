#!/usr/bin/env python3
"""Reproduce B calibration and matched-window evaluation without network access."""

import argparse
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from wave import Error as WaveError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.packages.contracts import ContractError, validate
from src.plugins.perception import InferenceLane, LocalVoice, VoiceStore
from src.plugins.perception.evaluation import (
    METHODS, SimulatedEncoder, SimulatedVoice, calibrate, environment, evaluate,
)
from src.plugins.perception.evaluation_inputs import load_enrollment, load_windows, local_file, read_pcm, require, session_split
from src.plugins.perception.models import LocalSemanticEncoder, LocalSpeakerEncoder


SCHEMA_DIGEST = "833b7c84941866608cfd1c7956f90f50ee1c65493b7702414dbc8c2e4c23071e"


def _arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--provider", choices=("all", *METHODS), default="all")
    parser.add_argument("--split", choices=("dev", "heldout"), default="heldout")
    parser.add_argument("--source", choices=("SIMULATION", "REAL"), default="SIMULATION")
    parser.add_argument("--timeout-ms", type=int, default=180)
    parser.add_argument("--approved-local-data", action="store_true")
    parser.add_argument("--semantic-model", type=Path)
    parser.add_argument("--semantic-sha256")
    parser.add_argument("--voice-model", type=Path)
    parser.add_argument("--voice-sha256")
    parser.add_argument("--private-root", type=Path)
    return parser.parse_args()


def _real_models(args, methods, rows, partitions, stack):
    encoder = None
    voice = None
    if any(method != "basic" for method in methods):
        require(args.semantic_model is not None and args.semantic_sha256 is not None,
                "semantic comparison requires an approved local model and digest")
        encoder = LocalSemanticEncoder(args.semantic_model, args.semantic_sha256)
    if "voice" in methods:
        require(all(value is not None for value in (args.voice_model, args.voice_sha256, args.private_root)),
                "voice comparison requires an approved local model, digest and private root")
        require({partitions[row["session_id"]] for row in rows if row["wav"] is not None and row["speaker_evaluable"]}
                == {"dev", "heldout"}, "voice comparison needs consented audio in both partitions")
        require({partitions[row["session_id"]] for row in rows if row["wav"] is not None and row["speaker_evaluable"]
                 and row["speaker_id"] is None} == {"dev", "heldout"}, "voice comparison needs unknown probes in both partitions")
        private = args.private_root.resolve(strict=True)
        require(not str(private).startswith("\\\\") and not any((part / ".git").exists() for part in (private, *private.parents)),
                "private root must be local and outside repositories")
        root = stack.enter_context(TemporaryDirectory(dir=private))
        speaker = LocalSpeakerEncoder(args.voice_model, args.voice_sha256)
        voice = LocalVoice(VoiceStore(root, "b-evaluation", speaker.sha256), speaker)
        for member, path in load_enrollment(args.dataset, rows):
            require(voice.enroll(member, read_pcm(path, max_seconds=40), consented=True), "local enrollment failed")
    return encoder, voice


def generate(args, stack):
    require(1 <= args.timeout_ms <= 1000, "unsupported timeout")
    require(sha256((ROOT / "src/packages/contracts/schema.json").read_bytes()).hexdigest() == SCHEMA_DIGEST,
            "A02 schema digest mismatch")
    root = args.dataset.resolve(strict=True)
    if args.source == "REAL":
        require(args.approved_local_data and not str(root).startswith("\\\\")
                and not any((part / ".git").exists() for part in (root, *root.parents)),
                "REAL requires consent and a private local dataset outside repositories")
    rows = load_windows(root, args.source, validate)
    partitions = session_split(row["session_id"] for row in rows)
    dev = [row for row in rows if partitions[row["session_id"]] == "dev"]
    selected = [row for row in rows if partitions[row["session_id"]] == args.split]
    methods = METHODS if args.provider == "all" else (args.provider,)
    signals = None
    if args.source == "SIMULATION":
        models = json.loads(local_file(root, "synthetic_models.json").read_text(encoding="utf-8"))
        semantic = SimulatedEncoder(models["concepts"])
        voice = SimulatedVoice(models["signals"])
        signals = models["windows"]
        models_used = {"semantic": "SIMULATION fixture encoder", "voice": "SIMULATION fixture scores"}
    else:
        semantic, voice = _real_models(args, methods, rows, partitions, stack)
        models_used = {"semantic_sha256": args.semantic_sha256 if semantic else None,
                       "voice_sha256": args.voice_sha256 if voice else None}
    lane = InferenceLane()
    thresholds = calibrate(dev, methods, semantic, voice, signals, args.timeout_ms, lane)
    return {
        "source": args.source, "schema_sha256": SCHEMA_DIGEST, "split": args.split,
        "calibrated_on": "dev", "split_seed": "rehearsal-b-v1", "thresholds": asdict(thresholds),
        "partition_sessions": {name: list(partitions.values()).count(name) for name in ("dev", "heldout")},
        "partition_windows": {"dev": len(dev), "heldout": len(rows) - len(dev)},
        "environment": environment(args.timeout_ms), "models": models_used,
        "results": {method: evaluate(selected, method, thresholds, semantic, voice, signals, args.timeout_ms, lane)
                    for method in methods},
    }


def main():
    args = _arguments()
    try:
        with ExitStack() as resources:
            report = generate(args, resources)
            args.report.write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")
    except (ValueError, OSError, ImportError, RuntimeError, ContractError, KeyError, TypeError, EOFError, WaveError):
        # Input errors can contain private directories, labels or transcript text.
        print("Evaluation failed. Check contract, dataset format, model provisioning and report destination.", file=sys.stderr)
        return 2
    print(f"{args.source} evaluation completed for {args.split} ({len(report['results'])} configurations).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
