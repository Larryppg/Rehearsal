from copy import deepcopy

from src.packages.contracts import validate
from src.plugins.perception import Basis, PerceptionConfig, PerceptionProvider
from src.plugins.perception.evaluation import SimulatedEncoder
from src.tests.unit.test_b01 import sample


def observe(provider, chunk, ctx, **options):
    return provider.observe(chunk, ctx, basis=Basis.capture(ctx, chunk["source_id"], chunk["epoch"]), **options)


def item(items, kind):
    return next(value for value in items if value["kind"] == kind)


def test_multilingual_paraphrase_still_uses_frozen_observation_and_read_only_context():
    final, ctx = sample()
    validate("AlignmentContext", ctx)
    text = "必须陈述的观点会完整保留。"
    encoder = SimulatedEncoder([[final["text"], text]])
    enhanced = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True), semantic_encoder=encoder)
    basic = PerceptionProvider(PerceptionConfig(enabled=True))
    chunk = dict(final, text=text, language="zh")
    frozen = deepcopy((chunk, ctx))
    prediction = item(observe(enhanced, chunk, ctx), "ALIGNMENT")
    assert prediction["candidate_id"] == "s1" and prediction["reason"] == "semantic_candidate"
    validate("Observation", prediction)
    assert item(observe(basic, chunk, ctx), "ALIGNMENT")["candidate_id"] is None
    assert (chunk, ctx) == frozen


def test_global_recovery_needs_distinct_recent_finals():
    final, ctx = sample()
    ctx["snapshot"].update(track_state="OFF_SCRIPT")
    text = "The clients synchronize confirmed decisions."
    chunk = dict(final, text=text, chunk_id="current", start_ms=4100, end_ms=7100)
    provider = PerceptionProvider(PerceptionConfig(enabled=True))
    assert item(observe(provider, chunk, ctx), "ALIGNMENT")["candidate_id"] is None
    ctx["recent_chunks"] = [dict(final, text=text, chunk_id="earlier")]
    prediction = item(observe(provider, chunk, ctx), "ALIGNMENT")
    assert prediction["candidate_id"] == "s3"
    assert prediction["evidence_chunk_ids"] == ["earlier", "current"]
    ctx["recent_chunks"][0]["epoch"] = 0
    assert item(observe(provider, chunk, ctx), "ALIGNMENT")["candidate_id"] is None


def test_explicit_low_asr_confidence_keeps_uncertain():
    final, ctx = sample()
    final["confidence"] = .3
    result = observe(PerceptionProvider(PerceptionConfig(enabled=True)), final, ctx)
    assert {event["kind"] for event in result} == {"ALIGNMENT", "IDENTITY"}
    assert all(event["candidate_id"] is None for event in result)
