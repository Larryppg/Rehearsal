from src.plugins.perception import Basis, PerceptionConfig, PerceptionProvider, VoiceSample
from src.plugins.perception.evaluation import SimulatedEncoder, SimulatedVoice
from src.tests.unit.test_b01 import sample
from src.tests.unit.test_b03 import item, observe


SCRIPT = "The scheduler validates approved variants."
INTRO = "Hi, I am Bailey. " + SCRIPT


def followup(previous_text="Over to Bailey."):
    final, ctx = sample()
    ctx["snapshot"].update(slide_id="p2")
    ctx["recent_chunks"] = [dict(final, text=previous_text, chunk_id="prior")]
    chunk = dict(final, chunk_id="current", start_ms=4000, end_ms=7000, text=INTRO)
    encoder = SimulatedEncoder([[SCRIPT, INTRO]])
    return chunk, ctx, encoder


def candidate(provider, chunk, ctx, **options):
    return item(observe(provider, chunk, ctx, **options), "IDENTITY")


def test_handoff_waits_for_independent_self_introduction():
    chunk, ctx, encoder = followup()
    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True), semantic_encoder=encoder)
    invitation = ctx["recent_chunks"][0]
    assert candidate(provider, invitation, ctx)["candidate_id"] is None
    found = candidate(provider, chunk, ctx)
    assert found["candidate_id"] == "b"
    assert found["evidence_chunk_ids"] == ["prior", "current"]
    assert ctx["snapshot"]["active_speaker"] == "a"
    ctx["recent_chunks"] = [dict(chunk)]
    assert candidate(provider, chunk, ctx)["candidate_id"] is None


def test_quote_and_expired_handoff_do_not_switch():
    chunk, ctx, encoder = followup('She said, “I am Bailey.”')
    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True), semantic_encoder=encoder)
    assert candidate(provider, chunk, ctx)["candidate_id"] is None
    ctx["recent_chunks"][0]["text"] = "Over to Bailey."
    chunk.update(start_ms=12000, end_ms=15000)
    assert candidate(provider, chunk, ctx)["candidate_id"] is None


def test_unknown_and_conflicting_voice_cannot_force_switch():
    chunk, ctx, encoder = followup()
    voice = SimulatedVoice({"known": ["b", .96, .25], "unknown": ["b", .41, .03], "conflict": ["c", .96, .33]})
    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True, voice=True),
                                  semantic_encoder=encoder, voice_service=voice)
    basis = Basis.capture(ctx, chunk["source_id"], chunk["epoch"])
    for signal, expected, reason in (
        (b"known", "b", "identity_supported_by_distinct_finals"),
        (b"unknown", None, "voice_unknown"),
        (b"conflict", None, "identity_conflict"),
    ):
        result = candidate(provider, chunk, ctx, voice_sample=VoiceSample(basis, chunk["chunk_id"], signal, consented=True))
        assert result["candidate_id"] == expected and result["reason"] == reason


def test_temporal_and_manual_guards_for_wrong_switch():
    chunk, ctx, encoder = followup()
    ctx["recent_chunks"] = []
    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True), semantic_encoder=encoder)
    assert candidate(provider, chunk, ctx)["candidate_id"] is None
    assert all(event["kind"] != "IDENTITY" for event in observe(provider, chunk, ctx, identity_locked=True))


def test_voice_input_requires_current_consent_and_matching_job():
    chunk, ctx, encoder = followup()

    class UnreachableVoice:
        def match(self, *args, **kwargs):
            raise AssertionError("invalid audio must not reach voice inference")

    provider = PerceptionProvider(PerceptionConfig(enabled=True, semantic=True, voice=True),
                                  semantic_encoder=encoder, voice_service=UnreachableVoice())
    basis = Basis.capture(ctx, chunk["source_id"], chunk["epoch"])
    ctx["snapshot"]["audio_consent"] = False
    opted_in = VoiceSample(basis, chunk["chunk_id"], b"sim", consented=True)
    assert candidate(provider, chunk, ctx, voice_sample=opted_in)["candidate_id"] == "b"
    ctx["snapshot"]["audio_consent"] = True
    assert candidate(provider, chunk, ctx, voice_sample=VoiceSample(basis, "stale", b"sim", consented=True))["candidate_id"] == "b"
    assert candidate(provider, chunk, ctx, voice_sample=VoiceSample(basis, chunk["chunk_id"], b"sim"))["candidate_id"] == "b"
