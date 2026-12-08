from copy import deepcopy
import json
from pathlib import Path

import pytest

from src.packages.contracts import validate
from src.plugins.perception.evaluation_inputs import DatasetError, load_enrollment, load_windows, session_split


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/b"


def sample():
    context = json.loads((FIXTURES / "alignment_context.json").read_text(encoding="utf-8"))
    chunk = json.loads((FIXTURES / "transcript_final.json").read_text(encoding="utf-8"))
    return chunk, context


def test_session_split_is_deterministic_and_groups_every_final():
    sessions = ["a", "b", "a", "c", "b", "d", "e", "f"]
    first = session_split(sessions)
    assert first == session_split(reversed(sessions))
    assert sum(value == "heldout" for value in first.values()) == 2
    assert len(first) == 6 and set(first.values()) == {"dev", "heldout"}
    with pytest.raises(DatasetError):
        session_split(["a", "a"])


def test_annotation_template_and_fixtures_are_simulated_and_valid():
    annotation = json.loads((FIXTURES / "annotation.template.jsonl").read_text(encoding="utf-8"))
    assert annotation["source"] == "SIMULATION" and annotation["wav"] is None
    validate("TranscriptChunk", annotation["chunk"])
    rows = load_windows(FIXTURES / "simulation", "SIMULATION", validate)
    assert len(rows) == 81
    assert {row["session_id"] for row in rows} == {f"sim-{i:02d}" for i in range(1, 10)}
    assert all(row["wav"] is None and row["context"]["snapshot"]["source"] == "SIMULATION" for row in rows)


def test_duplicate_final_and_reused_recording_are_rejected(tmp_path):
    source = FIXTURES / "simulation"
    first = json.loads((source / "windows.jsonl").read_text(encoding="utf-8").splitlines()[0])
    (tmp_path / "base.json").write_bytes((source / "base.json").read_bytes())
    second = deepcopy(first)
    for session, error in ((first["session_id"], "duplicate"), ("different-session", "recording")):
        second["session_id"] = session
        (tmp_path / "windows.jsonl").write_text(f"{json.dumps(first)}\n{json.dumps(second)}\n", encoding="utf-8")
        with pytest.raises(DatasetError, match=error):
            load_windows(tmp_path, "SIMULATION", validate)


def test_reference_file_must_be_independent_and_consented(tmp_path):
    wav = tmp_path / "probe.wav"
    wav.touch()
    row = {"speaker_id": "a", "recording_id": "ref", "wav": "probe.wav", "consented": True}
    lines = tmp_path / "enrollment.jsonl"
    lines.write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(DatasetError, match="independent"):
        list(load_enrollment(tmp_path, [{"recording_id": "test", "wav": wav.resolve()}]))
    row["consented"] = False
    lines.write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(DatasetError, match="consent"):
        list(load_enrollment(tmp_path, []))
