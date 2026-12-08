import json
from pathlib import Path
import subprocess
import sys

from src.plugins.perception import InferenceLane
from src.plugins.perception import evaluation
from src.tests.unit.test_b01 import FIXTURES


def test_tuning_calls_use_development_windows_only(monkeypatch):
    calls = []

    def measure(rows, method, thresholds, *args):
        calls.extend((row["session_id"], method) for row in rows)
        metric = {"numerator": 0}
        return {key: metric for key in ("alignment_accuracy", "alignment_wrong_advances", "wrong_switches",
                                       "unknown_rejection", "speaker_accuracy_by_speech_ms")}

    monkeypatch.setattr(evaluation, "evaluate", measure)
    dev = [{"session_id": "only-dev"}]
    thresholds = evaluation.calibrate(dev, evaluation.METHODS, None, None, None, 180, InferenceLane())
    assert calls == [("only-dev", "semantic")] * 3 + [("only-dev", "voice")] * 3
    assert thresholds == evaluation.Thresholds(.87, .85)


def test_cli_report_has_comparable_denominators_and_no_private_payload(tmp_path):
    root = Path(__file__).resolve().parents[3]
    report = tmp_path / "result.json"
    command = [sys.executable, str(root / "src/scripts/evaluate.py"), "--dataset", str(FIXTURES / "simulation"),
               "--split", "heldout", "--provider", "all", "--report", str(report)]
    result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=30)
    assert "SIMULATION" in result.stdout
    raw = report.read_text(encoding="utf-8")
    data = json.loads(raw)
    assert data["source"] == "SIMULATION" and data["calibrated_on"] == "dev"
    assert data["partition_sessions"] == {"dev": 6, "heldout": 3}
    metrics = data["results"]
    assert set(metrics) == set(evaluation.METHODS)
    assert {method["windows"] for method in metrics.values()} == {27}
    assert {method["latency_ms"]["n"] for method in metrics.values()} == {27}
    assert {method["speaker_accuracy_by_speech_ms"]["denominator"] for method in metrics.values()} == {48600}
    assert all(method["mandatory_false_positives"] == 0 for method in metrics.values())
    assert metrics["semantic"]["alignment_coverage"]["numerator"] > metrics["basic"]["alignment_coverage"]["numerator"]
    assert metrics["voice"]["wrong_switches"]["numerator"] < metrics["semantic"]["wrong_switches"]["numerator"]
    assert not any(field in raw for field in ('"text"', '"chunk_id"', '"speaker_id"', '"embedding"', '"wav"', 'sim-01'))
