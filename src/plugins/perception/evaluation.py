"""Compare three provider configurations on the same labeled windows."""

from collections import Counter
from dataclasses import dataclass
from math import ceil
import platform
from time import perf_counter_ns

from .contract import Basis
from .evaluation_inputs import read_pcm
from .provider import PerceptionConfig, PerceptionProvider
from .voice import VoiceSample


METHODS = ("basic", "semantic", "voice")
SCENARIOS = frozenset({"read", "paraphrase", "cross_language", "off_script", "handoff", "self_intro",
                       "unknown", "conflict", "wrong_switch", "negation", "number_change", "jump", "repeat",
                       "noise", "gap", "mixed", "short", "overlap"})


@dataclass(frozen=True)
class Thresholds:
    semantic_min: float = .80
    voice_threshold: float = .75


def _fraction(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "value": round(numerator / denominator, 6) if denominator else None}


def _percentile(values, fraction):
    return round(sorted(values)[ceil(len(values) * fraction) - 1], 4) if values else None


def _one(items, kind):
    return next((item["candidate_id"] for item in items if item["kind"] == kind), None)


def evaluate(rows, method, thresholds, semantic_encoder, voice_service, simulation_signals=None, timeout_ms=180,
             semantic_lane=None):
    config = PerceptionConfig(enabled=True, semantic=method != "basic", voice=method == "voice",
                              semantic_min=thresholds.semantic_min, voice_threshold=thresholds.voice_threshold,
                              timeout_ms=timeout_ms)
    provider = PerceptionProvider(config, semantic_encoder=semantic_encoder, voice_service=voice_service,
                                  semantic_lane=semantic_lane)
    metrics, errors, health = Counter(), Counter(), Counter()
    latency = []
    for row in rows:
        chunk, ctx = row["chunk"], row["context"]
        active = ctx["snapshot"]["active_speaker"]
        basis = Basis.capture(ctx, chunk["source_id"], chunk["epoch"])
        voice_sample = None
        if config.voice:
            signal = (simulation_signals or {}).get(chunk["chunk_id"])
            if signal is not None:
                voice_sample = VoiceSample(basis, chunk["chunk_id"], signal.encode("ascii"), consented=True)
            elif row["wav"] is not None:
                voice_sample = VoiceSample(basis, chunk["chunk_id"], read_pcm(row["wav"], max_seconds=12), consented=True)
        start = perf_counter_ns()
        items = provider.observe(chunk, ctx, basis=basis, voice_sample=voice_sample)
        latency.append((perf_counter_ns() - start) / 1_000_000)
        health[provider.health()["state"]] += 1
        if any(item["reason"].startswith("lexical_fallback_") for item in items):
            metrics["semantic_fallbacks"] += 1
        segment, speaker = _one(items, "ALIGNMENT"), _one(items, "IDENTITY")
        expected_segment, expected_speaker = row["segment_id"], row["speaker_id"]
        scenario = row["scenario"] if row["scenario"] in SCENARIOS else "other"
        if expected_segment is not None:
            metrics["segment_eligible"] += 1
            metrics["segment_predicted"] += segment is not None
            metrics["segment_correct"] += segment == expected_segment
        if segment is not None and segment != expected_segment:
            errors[f"alignment:{scenario}"] += 1
            metrics["wrong_alignment"] += 1
        if row["speaker_evaluable"]:
            speech_ms = chunk["active_speech_ms"]
            metrics["speaker_ms"] += speech_ms
            metrics["speaker_predicted_ms"] += speech_ms if speaker is not None else 0
            if expected_speaker is not None and speaker == expected_speaker:
                metrics["speaker_correct_ms"] += speech_ms
            if expected_speaker is None:
                metrics["unknown_windows"] += 1
                metrics["unknown_rejected"] += speaker is None
            if active is not None:
                metrics["switch_opportunities"] += 1
                if speaker is not None and speaker != active and speaker != expected_speaker:
                    errors[f"wrong_switch:{scenario}"] += 1
                    metrics["wrong_switches"] += 1
            if speaker != expected_speaker:
                errors[f"speaker:{scenario}"] += 1
        expected_claims = set(row["covered_claim_ids"])
        proposed = {item["candidate_id"] for item in items if item["coverage_status"] == "COVERED"}
        metrics["claims_correct"] += len(proposed & expected_claims)
        metrics["claims_predicted"] += len(proposed)
        metrics["claims_expected"] += len(expected_claims)
        metrics["mandatory_false_positives"] += sum(
            claim["id"] in proposed - expected_claims and claim["mandatory"] for claim in ctx["plan"]["claims"]
        )
        for error, difference in (("false_cover", proposed - expected_claims), ("missed_cover", expected_claims - proposed)):
            if difference:
                errors[f"{error}:{scenario}"] += len(difference)
    return {
        "windows": len(rows), "alignment_accuracy": _fraction(metrics["segment_correct"], metrics["segment_predicted"]),
        "alignment_coverage": _fraction(metrics["segment_predicted"], metrics["segment_eligible"]),
        "alignment_wrong_advances": _fraction(metrics["wrong_alignment"], len(rows)),
        "speaker_accuracy_by_speech_ms": _fraction(metrics["speaker_correct_ms"], metrics["speaker_ms"]),
        "speaker_coverage_by_speech_ms": _fraction(metrics["speaker_predicted_ms"], metrics["speaker_ms"]),
        "unknown_rejection": _fraction(metrics["unknown_rejected"], metrics["unknown_windows"]),
        "wrong_switches": _fraction(metrics["wrong_switches"], metrics["switch_opportunities"]),
        "claim_precision": _fraction(metrics["claims_correct"], metrics["claims_predicted"]),
        "claim_recall": _fraction(metrics["claims_correct"], metrics["claims_expected"]),
        "mandatory_false_positives": metrics["mandatory_false_positives"],
        "latency_ms": {"n": len(latency), "p50": _percentile(latency, .50), "p95": _percentile(latency, .95)},
        "semantic_fallback_windows": metrics["semantic_fallbacks"], "provider_health_windows": dict(health),
        "errors_by_scenario": dict(sorted(errors.items())),
    }


def calibrate(dev, methods, encoder, voice, signals, timeout_ms, semantic_lane):
    """Choose on dev only. Use a fixed grid and ties favor the conservative threshold."""
    semantic_min, voice_threshold = .80, .75
    if any(method != "basic" for method in methods):
        def semantic_key(value):
            report = evaluate(dev, "semantic", Thresholds(value), encoder, None, signals, timeout_ms, semantic_lane)
            good = report["alignment_accuracy"]["numerator"]
            bad = report["alignment_wrong_advances"]["numerator"]
            return good - 2 * bad, value

        semantic_min = max((.72, .80, .87), key=semantic_key)
    if "voice" in methods:
        def voice_key(value):
            report = evaluate(dev, "voice", Thresholds(semantic_min, value), encoder, voice, signals, timeout_ms,
                              semantic_lane)
            return (-report["wrong_switches"]["numerator"], report["unknown_rejection"]["numerator"],
                    report["speaker_accuracy_by_speech_ms"]["numerator"], value)

        voice_threshold = max((.65, .75, .85), key=voice_key)
    return Thresholds(semantic_min, voice_threshold)


class SimulatedEncoder:
    """Deterministic predeclared paraphrases. A fixture double, never a live model."""

    sha256 = None
    simulation_only = True

    def __init__(self, groups):
        self._columns = {text.casefold(): index for index, group in enumerate(groups) for text in group}
        self._width = len(groups)

    def __call__(self, texts):
        extra = dict.fromkeys(text.casefold() for text in texts if text.casefold() not in self._columns)
        columns = self._columns | {key: self._width + index for index, key in enumerate(extra)}
        vectors = []
        for text in texts:
            vector = [0.] * (self._width + len(extra))
            vector[columns[text.casefold()]] = 1.
            vectors.append(vector)
        return vectors


class SimulatedVoice:
    simulation_only = True

    def __init__(self, signals):
        self._signals = signals

    def match(self, pcm, members, *, threshold, min_margin, timeout_seconds):
        from .voice import VoiceMatch

        member, score, margin = self._signals[pcm.decode("ascii")]
        return "READY", VoiceMatch(member if member in members and score >= threshold and margin >= min_margin else None,
                                   score, margin)


def environment(timeout_ms):
    return {"os": platform.system(), "os_release": platform.release(), "architecture": platform.machine(),
            "python": platform.python_version(), "backend": "CPU", "inference_timeout_ms": timeout_ms,
            "latency_scope": "observe call only, excluding ASR, audio I/O, Core and model startup"}
