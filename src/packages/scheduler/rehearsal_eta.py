"""Estimate remaining speech from observed rates and selected script blocks."""
from collections import deque
from dataclasses import dataclass, field
import math

from rehearsal_compiler import count_units

LANGUAGES = ("zh", "en")
LIMITS = {"zh": (60, 400), "en": (50, 250)}
HANDOFF_MS = 2000
PAUSE_RATIO = .12


def speech_ms(units: dict, pace: dict) -> float:
    return 60000 * sum(units[lang] / pace[lang] for lang in LANGUAGES)


def block_units(variant: dict, covered: set[str]) -> dict:
    return {lang: sum(block["units"][lang] for block in variant["blocks"]
                      if block["claim_id"] is None or block["claim_id"] not in covered)
            for lang in LANGUAGES}


def chosen(segment: dict, selected: dict) -> dict:
    return next(item for item in segment["variants"] if item["id"] == selected[segment["id"]])


@dataclass
class Sample:
    end: int
    active: int
    total: int
    language: str
    units: int
    pace: float


@dataclass
class Estimator:
    samples: dict[str, deque[Sample]] = field(default_factory=dict)
    high_ticks: int = 0
    low_ticks: int = 0
    warning: bool = False
    last_warning: int = -10000
    last_evaluation: int = -2000
    invalid: bool = False

    def ingest(self, member: dict, chunk: dict) -> None:
        active = chunk["active_speech_ms"]
        total = chunk["end_ms"] - chunk["start_ms"]
        units = count_units(chunk["text"])
        expected = speech_ms(units, member["pace_prior"])
        if not active or not expected:
            return
        window = self.samples.setdefault(member["id"], deque(maxlen=180))
        for lang in LANGUAGES:
            if not units[lang]:
                continue
            portion = 60000 * units[lang] / member["pace_prior"][lang] / expected
            rate = 60000 * units[lang] / (active * portion)
            lower, upper = LIMITS[lang]
            if lower <= rate <= upper:
                window.append(Sample(chunk["end_ms"], max(1, round(active * portion)),
                                     max(1, round(total * portion)), lang, units[lang], rate))
                self.invalid = False

    def reset(self) -> None:
        self.invalid = True
        self.samples.clear()
        self.high_ticks = self.low_ticks = 0
        self.warning = False

    def pace(self, member: dict, elapsed: int, healthy: bool) -> tuple[dict, dict, dict, str, float]:
        window = self.samples.get(member["id"], [])
        base = member["pace_prior"]
        rate, slower, faster = {}, {}, {}
        confidence = []
        prior = [sample for sample in window if elapsed - sample.end <= 30000]
        for lang in LANGUAGES:
            samples = [sample for sample in prior if sample.language == lang]
            result = base[lang]
            for sample in samples:
                result = .75 * result + .25 * sample.pace
            rate[lang] = result
            active = sum(sample.active for sample in samples)
            speech_units = sum(sample.units for sample in samples)
            high = active >= 25000 and len(samples) >= 3
            confidence.append("HIGH" if high else "MEDIUM" if active >= 10000 and speech_units >= 15 else "LOW")
            values = sorted(sample.pace for sample in samples)
            slower[lang] = min(result, values[(len(values) - 1) // 5]) if len(values) >= 5 else result * .75
            faster[lang] = max(result, values[4 * (len(values) - 1) // 5]) if len(values) >= 5 else result * 1.25
        active = sum(sample.active for sample in prior)
        actual = sum(sample.total for sample in prior)
        pause = max(0.0, min(.5, (actual - active) / active)) if active >= 10000 else PAUSE_RATIO
        level = max(confidence, key=("LOW", "MEDIUM", "HIGH").index) if healthy and not self.invalid else "LOW"
        return rate, slower, faster, level, pause

    def evaluate(self, plan: dict, state: dict, segments: list[dict]) -> list[dict]:
        elapsed = state["elapsed_ms"]
        healthy = state["asr_state"] == "STREAMING" and state["identity_state"] == "ACTIVE" \
            and state["track_state"] != "OFF_SCRIPT"
        rates = {member["id"]: self.pace(member, elapsed, healthy) for member in plan["members"]}
        covered = {key for key, value in state["coverage"].items() if value["status"] == "COVERED"}
        remaining = {key: [0, 0, 0] for key in rates}
        owner = state["active_speaker"]
        for segment in segments:
            key = segment["speaker_id"]
            current, slow, fast, _, pause = rates[key]
            words = block_units(chosen(segment, state["selected_variants"]), covered)
            bridge = HANDOFF_MS if owner is not None and owner != key else 0
            owner = key
            for index, pace in enumerate((current, fast, slow)):
                remaining[key][index] += math.ceil(speech_ms(words, pace) * (1 + pause)) + bridge
        estimates = []
        for key, (value, low, high) in remaining.items():
            estimates.append({"member_id": key, "remaining_ms": value, "low_ms": low, "high_ms": high,
                              "min_required_ms": None, "confidence": rates[key][3], "pace": rates[key][0],
                              "basis_state_rev": state["state_rev"],
                              "slack_ms": state["budget_ms"][key] - state["used_ms"][key] - value})
        value, low, high = (sum(item[index] for item in remaining.values()) for index in range(3))
        measured = rates.get(state["active_speaker"])
        estimates.append({"member_id": None, "remaining_ms": value, "low_ms": low, "high_ms": high,
                          "min_required_ms": None, "confidence": measured[3] if measured else "LOW",
                          "pace": measured[0] if measured else {"zh": 220, "en": 130},
                          "basis_state_rev": state["state_rev"],
                          "slack_ms": plan["total_ms"] - elapsed - value})
        return estimates

    def check_risk(self, estimate: dict, elapsed: int) -> str | None:
        if estimate["confidence"] == "LOW":
            self.high_ticks = self.low_ticks = 0
            if self.warning:
                self.warning = False
                return "clear"
            return None
        self.high_ticks = self.high_ticks + 1 if estimate["slack_ms"] <= -10000 else 0
        self.low_ticks = self.low_ticks + 1 if estimate["slack_ms"] > -5000 else 0
        if not self.warning and self.high_ticks >= 3 and elapsed - self.last_warning >= 10000:
            self.warning = True
            self.last_warning = elapsed
            return "warn"
        if self.warning and self.low_ticks >= 3:
            self.warning = False
            return "clear"
        return None
