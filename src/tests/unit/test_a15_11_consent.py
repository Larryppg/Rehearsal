import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/packages/session-core"))
from rehearsal_core import Transition, initialize, replay


def test_new_speaker_cannot_inherit_consent():
    plan = json.loads((ROOT / "src/tests/fixtures/session_simulation.json").read_text(encoding="utf8"))["plan"]
    first = initialize("stage", plan, "REHEARSAL", "REAL", "host")
    change = Transition(replay([first]), "host")
    change.emit("audio.consent_changed", allowed=True, record_audio=True)
    change.emit("speaker.changed", speaker_id="b", identity_state="ACTIVE", reason="交接", evidence_chunk_ids=[])
    assert not change.state["audio_consent"] and not change.state["record_audio"]
    assert replay([first, *change.events]) == change.state
