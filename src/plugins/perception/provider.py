"""Optional candidate provider. Call from a bounded worker outside Core's lock."""

from dataclasses import dataclass
from time import monotonic

from .contract import eligible, filter_observations, inferred_basis, observation, previous_final
from .coverage import claim_suggestions
from .identity import identity_candidate
from .matching import blocks_for, match_blocks, rank_segments, semantic_scores, words, MAX_TEXT
from .runtime import InferenceLane


PROVIDER_ID = "b.perception"
PROVIDER_VERSION = "1.0.0"


@dataclass(frozen=True)
class PerceptionConfig:
    enabled: bool = False
    semantic: bool = False
    voice: bool = False
    timeout_ms: int = 180
    semantic_min: float = .80
    voice_threshold: float = .75
    voice_margin: float = .12

    def __post_init__(self):
        if not 1 <= self.timeout_ms <= 1000 or not all(
            0 <= score <= 1 for score in (self.semantic_min, self.voice_threshold, self.voice_margin)
        ):
            raise ValueError("invalid perception bounds")


class PerceptionProvider:
    def __init__(self, config=PerceptionConfig(), *, semantic_encoder=None, voice_service=None, semantic_lane=None):
        self.config = config
        self._semantic = semantic_encoder
        self._voice = voice_service
        self._lane = semantic_lane if semantic_lane is not None else InferenceLane()
        self._semantic_health = "READY" if semantic_encoder is not None else "MISSING"
        self._voice_health = "READY" if voice_service is not None else "MISSING"

    def health(self):
        if not self.config.enabled:
            state = "DISABLED"
        elif self.config.semantic and self._semantic_health != "READY" or self.config.voice and self._voice_health != "READY":
            state = "DEGRADED"
        else:
            state = "READY"
        return {"id": PROVIDER_ID, "version": PROVIDER_VERSION, "contract_version": "1.0.0",
                "enabled": self.config.enabled, "state": state}

    def observe(self, chunk, ctx, *, basis=None, voice_sample=None, identity_locked=False):
        """Read ctx. Explicit basis comes from the currently authorized audio source."""
        if not self.config.enabled:
            return []
        if basis is None:
            basis = inferred_basis(chunk, ctx)
        if basis is None or not eligible(chunk, ctx, basis):
            return []
        state = ctx["snapshot"]
        if state["track_state"] == "MANUAL":
            return []

        def emit(kind, candidate, score, margin, reason, **options):
            return observation(PROVIDER_ID, kind, basis, chunk, candidate, score, margin, reason, **options)

        text = chunk["text"]
        if (chunk["confidence"] is not None and chunk["confidence"] < .5) or not words(text) or len(text) > MAX_TEXT:
            return [emit(kind, None, 0., 0., "insufficient_transcript_evidence") for kind in ("ALIGNMENT", "IDENTITY")]
        plan = ctx["plan"]
        blocks = blocks_for(ctx) if len(plan["segments"]) <= 96 and len(plan["members"]) <= 32 else ()
        if not blocks:
            return [emit(kind, None, 0., 0., "no_supported_plan_blocks") for kind in ("ALIGNMENT", "IDENTITY")]

        deadline = monotonic() + self.config.timeout_ms / 1000
        prior = previous_final(chunk, ctx)
        if prior is not None and len(prior["text"]) > MAX_TEXT:
            prior = None
        texts = [text] + ([prior["text"]] if prior else [])
        scores = None
        live = state["source"] == "REAL"
        if self.config.semantic and live and getattr(self._semantic, "simulation_only", False):
            self._semantic_health = "UNAVAILABLE"
        elif self.config.semantic and self._semantic is not None:
            remaining = max(0., deadline - monotonic())
            self._semantic_health, scores = self._lane.run(lambda: semantic_scores(self._semantic, texts, blocks), remaining)
        matches = match_blocks(text, blocks, scores[0] if scores is not None else ())
        prior_matches = match_blocks(prior["text"], blocks, scores[1] if scores is not None else ()) if prior else []
        top, margin = rank_segments(ctx, matches, self.config.semantic_min)
        former, former_margin = rank_segments(ctx, prior_matches, self.config.semantic_min)
        certain = top and top.text_score >= .65 and top.score >= .72 and margin >= .12
        stable = certain and former and top.id == former.id and former.score >= .72 and former_margin >= .12
        immediate = certain and top.score >= .88 and margin >= .18 and top.text_score >= .85 and len(words(text)) >= 5
        method = "semantic" if top and top.semantic else "lexical"
        if self.config.semantic and scores is None:
            method = "lexical_fallback_" + self._semantic_health.lower()
        result = [emit("ALIGNMENT", top.id if immediate or stable else None, top.score if top else 0., margin,
                       method + ("_candidate" if immediate or stable else "_uncertain"),
                       prior=prior if stable and not immediate else None)]

        members = {member["id"] for member in plan["members"]}
        voice = None
        remaining = deadline - monotonic()
        if self.config.voice and live and getattr(self._voice, "simulation_only", False):
            self._voice_health = "UNAVAILABLE"
        elif (self.config.voice and self._voice is not None and voice_sample is not None and not identity_locked
                and state["audio_consent"] is True and voice_sample.consented is True and voice_sample.basis == basis
                and voice_sample.chunk_id == chunk["chunk_id"] and remaining > 0):
            self._voice_health, voice = self._voice.match(voice_sample.pcm, members,
                                                         threshold=self.config.voice_threshold,
                                                         min_margin=self.config.voice_margin,
                                                         timeout_seconds=remaining)
            if voice is not None and voice.candidate_id is not None and voice.candidate_id not in members:
                self._voice_health, voice = "FAILED", None
        identity_reason = "identity_locked"
        if not identity_locked:
            candidate, score, gap, identity_reason, evidence = identity_candidate(
                chunk, prior, matches, prior_matches, ctx, voice, self.config.semantic_min,
            )
            result.append(emit("IDENTITY", candidate, score, gap, identity_reason, prior=evidence))
        if identity_reason in {"identity_matches_current", "identity_uncertain", "identity_locked"}:
            for claim, status, score, reason in claim_suggestions(chunk, ctx, matches, top, self.config.semantic_min):
                result.append(emit("COVERAGE", claim, score, 0., reason, status=status))
        return filter_observations(result, chunk, ctx, sent=basis, current=basis, providers={PROVIDER_ID})
