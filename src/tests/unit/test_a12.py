from rehearsal.rooms import Rooms
from rehearsal_eta import Estimator, speech_ms


def test_reference_eta_and_warning_hysteresis():
    assert speech_ms({"zh": 0, "en": 210}, {"zh": 220, "en": 120}) == 105000
    assert speech_ms({"zh": 110, "en": 65}, {"zh": 220, "en": 130}) == 60000
    estimator = Estimator()
    risk = {"confidence": "MEDIUM", "slack_ms": -10000}
    assert [estimator.check_risk(risk, elapsed) for elapsed in (2000, 4000, 6000)] == [None, None, "warn"]
    safe = {"confidence": "MEDIUM", "slack_ms": 0}
    assert [estimator.check_risk(safe, elapsed) for elapsed in (8000, 10000, 12000)] == [None, None, "clear"]


def test_active_mixed_samples_and_downgrade_on_gap():
    estimator = Estimator()
    member = {"id": "a", "pace_prior": {"zh": 220, "en": 130}}
    estimator.ingest(member, {"active_speech_ms": 12000, "start_ms": 0, "end_ms": 12000,
                              "text": "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty twentyone twentytwo twentythree twentyfour"})
    rates, lower, upper, confidence, _ = estimator.pace(member, 12000, healthy=True)
    assert confidence == "MEDIUM"
    assert lower["en"] < rates["en"] < upper["en"]
    estimator.reset()
    assert estimator.pace(member, 14000, healthy=True)[3] == "LOW"
