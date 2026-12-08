from copy import deepcopy
from dataclasses import replace
from threading import Event
from time import monotonic

import pytest

from src.packages.contracts import validate
from src.plugins.perception import Basis, PROVIDER_ID, PerceptionConfig, PerceptionProvider, filter_observations
from src.tests.unit.test_b01 import sample
from src.tests.unit.test_b03 import item, observe


@pytest.mark.parametrize("basis_change", [{"epoch": 2}, {"plan_rev": "new-plan"}, {"state_rev": 3},
                                         {"source_id": "next-mic"}, {"session_id": "next-session"}])
def test_dispatch_and_return_reject_stale_work(basis_change):
    final, ctx = sample()
    basis = Basis.capture(ctx, final["source_id"], final["epoch"])
    changed = replace(basis, **basis_change)
    provider = PerceptionProvider(PerceptionConfig(enabled=True))
    assert provider.observe(final, ctx, basis=changed) == []
    result = provider.observe(final, ctx, basis=basis)
    assert result and filter_observations(result, final, ctx, sent=basis, current=basis, providers={PROVIDER_ID}) == result
    assert filter_observations(result, final, ctx, sent=basis, current=changed, providers={PROVIDER_ID}) == []


def test_partial_disabled_and_missing_model_baseline():
    final, ctx = sample()
    disabled = PerceptionProvider()
    assert disabled.observe(final, ctx) == []
    assert validate("ProviderMeta", disabled.health())["state"] == "DISABLED"
    missing = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True, voice=True))
    assert validate("ProviderMeta", missing.health())["state"] == "DEGRADED"
    assert observe(missing, dict(final, kind="partial"), ctx) == []
    assert observe(missing, final, ctx) == missing.observe(final, ctx)
    alignment = item(observe(missing, final, ctx), "ALIGNMENT")
    assert alignment["candidate_id"] == "s1" and alignment["reason"] == "lexical_fallback_missing_candidate"
    assert "embedding" not in str(observe(missing, final, ctx))


def test_illegal_candidates_and_evidence_are_filtered():
    final, ctx = sample()
    basis = Basis.capture(ctx, final["source_id"], final["epoch"])
    provider = PerceptionProvider(PerceptionConfig(enabled=True))
    result = provider.observe(final, ctx, basis=basis)
    alignment = item(result, "ALIGNMENT")
    claim = item(result, "COVERAGE")
    assert claim["coverage_status"] == "COVERED"
    bad = [dict(alignment, candidate_id="absent"), dict(alignment, audio="private"),
           dict(alignment, evidence_chunk_ids=["other-epoch", final["chunk_id"]]),
           dict(alignment, score=float("nan")), dict(alignment, margin=.01),
           dict(claim, candidate_id="c3"), dict(claim, coverage_status=None),
           dict(alignment, reason="", provider_id="alien"), dict(alignment, basis_state_rev=0)]
    assert not filter_observations(bad, final, ctx, sent=basis, current=basis, providers={PROVIDER_ID})
    low = dict(final, confidence=.1)
    assert not filter_observations(result, low, ctx, sent=basis, current=basis, providers={PROVIDER_ID})


def test_timeout_falls_back_and_inflight_work_does_not_queue():
    final, ctx = sample()
    release = Event()
    calls = []

    def blocked_encoder(texts):
        calls.append(len(texts))
        release.wait(2)
        return [(1.,)] * len(texts)

    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True, timeout_ms=20),
                                  semantic_encoder=blocked_encoder)
    original = deepcopy(ctx)
    try:
        started = monotonic()
        timed_out = item(observe(provider, final, ctx), "ALIGNMENT")
        busy = item(observe(provider, final, ctx), "ALIGNMENT")
        assert monotonic() - started < .8
        assert timed_out["reason"] == "lexical_fallback_timeout_candidate"
        assert busy["reason"] == "lexical_fallback_busy_candidate"
        assert timed_out["candidate_id"] == busy["candidate_id"] == "s1"
        assert len(calls) == 1
        assert provider.health()["state"] == "DEGRADED"
        assert ctx == original
    finally:
        release.set()


def test_encoder_failure_uses_lexical_without_leaking_error():
    final, ctx = sample()

    def broken(texts):
        raise RuntimeError("private inference text")

    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True), semantic_encoder=broken)
    result = observe(provider, final, ctx)
    assert item(result, "ALIGNMENT")["reason"] == "lexical_fallback_failed_candidate"
    assert "private inference text" not in str(result)


def test_live_session_cannot_use_simulation_models():
    final, ctx = sample()
    ctx["snapshot"]["source"] = "REAL"

    class FixtureEncoder:
        simulation_only = True

        def __call__(self, texts):
            raise AssertionError("simulation cannot run in live session")

    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True), semantic_encoder=FixtureEncoder())
    result = observe(provider, final, ctx)
    assert item(result, "ALIGNMENT")["reason"] == "lexical_fallback_unavailable_candidate"
    assert provider.health()["state"] == "DEGRADED"
