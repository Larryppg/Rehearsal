import pytest

from src.plugins.perception import PerceptionConfig, PerceptionProvider
from src.plugins.perception.evaluation import SimulatedEncoder
from src.tests.unit.test_b01 import sample
from src.tests.unit.test_b03 import observe


def coverage(exact, observed, critical=(), *, ctx=None):
    final, original = sample()
    ctx = original if ctx is None else ctx
    ctx["plan"]["segments"][0]["variants"][0]["blocks"][0]["text"] = exact
    ctx["plan"]["claims"][0].update(text=exact, critical_tokens=list(critical))
    final.update(text=observed)
    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True),
                                  semantic_encoder=SimulatedEncoder([[exact, observed]]))
    return [item for item in observe(provider, final, ctx) if item["kind"] == "COVERAGE"]


@pytest.mark.parametrize(("expected", "transcript", "required"), [
    ("The test includes 42 valid examples.", "The test includes 24 valid examples.", ("42",)),
    ("The test includes 42 valid examples.", "The test includes 24 valid examples.", ()),
    ("The test includes 42 valid examples.", "The test does not include 42 valid examples.", ("42",)),
    ("The final reading was -12 percent.", "The final reading was +12 percent.", ()),
    ("样本总数需要达到42才能通过。", "样本总数需要达到24才能通过。", ()),
    ("The test includes several complete examples.", '“The test includes several complete examples.”', ()),
])
def test_fixed_negation_number_and_quote_cases_remain_uncertain(expected, transcript, required):
    result = coverage(expected, transcript, required)
    assert [(item["candidate_id"], item["coverage_status"]) for item in result] == [("c1", "UNCERTAIN")]


def test_paraphrase_is_suggested_and_skipped_segments_remain_uncovered():
    exact = "The required claims are kept intact."
    paraphrase = "The essential statements remain protected."
    result = coverage(exact, paraphrase)
    assert result[0]["reason"] == "claim_possible_paraphrase"
    assert result[0]["coverage_status"] == "PARTIAL"
    final, ctx = sample()
    final["text"] = "The scheduler validates approved variants."
    candidates = observe(PerceptionProvider(PerceptionConfig(enabled=True)), final, ctx)
    assert not any(item["kind"] == "COVERAGE" for item in candidates)
    assert ctx["snapshot"]["coverage"]["c3"]["status"] == "UNSEEN"


def test_repetition_only_adds_new_traceable_evidence():
    final, ctx = sample()
    exact = final["text"]
    previous = ctx["snapshot"]["coverage"]["c1"]
    previous.update(status="COVERED", evidence_chunk_ids=["older"])
    assert coverage(exact, exact, ctx=ctx)[0]["reason"] == "claim_repeated_with_new_final"
    previous["evidence_chunk_ids"].append(final["chunk_id"])
    assert coverage(exact, exact, ctx=ctx) == []
