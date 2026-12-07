"""Benchmark local streaming ASR on annotated, pre-existing PCM recordings."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
from time import perf_counter
from unicodedata import normalize
from uuid import uuid4
import wave

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src/packages" / name) for name in ("providers", "script-compiler")] + [str(ROOT)]
from rehearsal_perception import edit_distance, pattern_mask
from rehearsal_speech import PACKET_SAMPLES, SAMPLE_RATE, SherpaSpeech


def normalize_units(text: str, language: str) -> tuple[str, ...]:
    value = normalize("NFKC", text).casefold()
    if language == "zh":
        return tuple(re.findall(r"[\u3400-\u9fff]", value))
    return tuple(re.findall(r"[a-z0-9]+", value.replace("’", "").replace("'", "")))


def decode(provider: SherpaSpeech, path: Path) -> tuple[str, float, float, float | None]:
    with wave.open(str(path), "rb") as file:
        if (file.getframerate(), file.getnchannels(), file.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            raise ValueError("Benchmark audio must be 16 kHz mono PCM16 WAV")
        audio = file.readframes(file.getnframes())
    total = len(audio) / (SAMPLE_RATE * 2)
    if total <= 0:
        raise ValueError("Audio file is empty")
    provider.start(uuid4().hex, 1)
    audio_with_tail = audio + bytes(3 * SAMPLE_RATE * 2)
    text = []
    latency = None
    started = perf_counter()
    for position in range(0, len(audio_with_tail), PACKET_SAMPLES * 2):
        pcm = audio_with_tail[position:position + PACKET_SAMPLES * 2]
        before = perf_counter()
        for part in provider.accept(pcm, position // 2):
            if part["kind"] == "final":
                text.append(part["text"])
                latency = max(0, ((position + len(pcm)) / 2 / SAMPLE_RATE - total) * 1000)
                latency += (perf_counter() - before) * 1000
    for part in provider.flush():
        text.append(part["text"])
        latency = 3000.0
    return " ".join(text), total, perf_counter() - started, latency


def benchmark(manifest: Path, model: Path, source: str) -> dict:
    rows = json.loads(manifest.read_text(encoding="utf-8"))
    if not rows:
        raise ValueError("No benchmark recordings")
    started = perf_counter()
    provider = SherpaSpeech(model, 2, 0)
    load_seconds = perf_counter() - started
    group = {"zh": [], "en": []}
    for index, row in enumerate(rows):
        language = row["language"]
        file = (manifest.parent / row["file"]).resolve()
        if not file.is_relative_to(manifest.parent.resolve()):
            raise ValueError("Benchmark recordings must sit beside their manifest")
        text, seconds, processing, latency = decode(provider, file)
        reference = normalize_units(row["reference"], language)
        recognized = normalize_units(text, language)
        if not reference:
            raise ValueError(f"No gold reference tokens for clip {index + 1}")
        errors = edit_distance(len(reference), pattern_mask(reference), recognized)
        group[language].append({"clip": index + 1, "audio_seconds": round(seconds, 4),
                                "processing_seconds": round(processing, 5), "reference_units": len(reference),
                                "errors": errors, "has_final": bool(text),
                                "post_clip_final_proxy_ms": round(latency, 2) if latency is not None else None})
    summaries = {}
    for language, items in group.items():
        if not items:
            continue
        duration = sum(item["audio_seconds"] for item in items)
        timings = sorted(item["post_clip_final_proxy_ms"] for item in items if item["post_clip_final_proxy_ms"] is not None)
        units = sum(item["reference_units"] for item in items)
        summaries[language] = {
            "metric": "CER" if language == "zh" else "WER", "clips": len(items),
            "audio_seconds": round(duration, 2), "clips_with_final": sum(item["has_final"] for item in items),
            "errors": sum(item["errors"] for item in items), "reference_units": units,
            "error_rate": round(sum(item["errors"] for item in items) / units, 5),
            "rtf_with_tail_processing": round(sum(item["processing_seconds"] for item in items) / duration, 4),
            "post_clip_final_proxy_p95_ms": timings[math.ceil(.95 * len(timings)) - 1] if timings else None,
        }
    return {"source": source, "method": "offline prerecorded PCM benchmark", "model_load_seconds": round(load_seconds, 3),
            "summary": summaries, "clips": group}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=ROOT / "models/zipformer-zh-en")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--source", choices=("PUBLIC_RECORDING", "SIMULATION"), required=True)
    args = parser.parse_args()
    results = benchmark(args.manifest, args.model, args.source)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results["summary"], indent=2))
    if any(result["clips_with_final"] == 0 for result in results["summary"].values()):
        raise SystemExit("A language has no decoded final result")


if __name__ == "__main__":
    main()
