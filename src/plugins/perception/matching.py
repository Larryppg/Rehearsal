"""Multilingual block ranking with a bounded lexical path."""

from collections import Counter
from dataclasses import dataclass
import re
from unicodedata import normalize

from .voice import cosine, unit_vector


MAX_TEXT = 1000
MAX_BLOCKS = 96
MAX_TOKENS = 64
TOKEN = re.compile(r"[\u3400-\u9fff\u3040-\u30ff]|[^\W\d_]+(?:['’][^\W\d_]+)*|\d+(?:[.,]\d+)*", re.UNICODE)


def normalized(text):
    return normalize("NFKC", text).casefold()


def words(text):
    return tuple(TOKEN.findall(normalized(text[:MAX_TEXT]))[:MAX_TOKENS])


def lexical(left, right):
    if not left or not right:
        return 0.
    if left == right:
        return 1.
    # A short exact substring supports localization; it cannot confirm coverage.
    if len(left) <= len(right) and any(right[i:i + len(left)] == left for i in range(len(right) - len(left) + 1)):
        return 1.
    unigrams = sum((Counter(left) & Counter(right)).values())
    bigrams = sum((Counter(zip(left, left[1:])) & Counter(zip(right, right[1:]))).values())
    return .6 * (2 * unigrams / (len(left) + len(right))) + .4 * (2 * bigrams / max(1, len(left) + len(right) - 2))


@dataclass(frozen=True)
class Block:
    segment: dict
    data: dict


def blocks_for(ctx):
    selected = ctx["snapshot"]["selected_variants"]
    result = []
    for segment in ctx["plan"]["segments"]:
        variant = next((variant for variant in segment["variants"] if variant["id"] == selected.get(segment["id"])
                        and variant["status"] == "APPROVED"), None)
        if variant is None:
            continue
        if len(result) + len(variant["blocks"]) > MAX_BLOCKS:
            return ()
        result.extend(Block(segment, block) for block in variant["blocks"])
    return result


def semantic_scores(encoder, texts, blocks):
    inputs = [text[:MAX_TEXT] for text in texts] + [block.data["text"][:MAX_TEXT] for block in blocks]
    vectors = [unit_vector(vector) for vector in encoder(inputs)]
    if len(vectors) != len(inputs):
        raise ValueError("model output count mismatch")
    return [[max(0., cosine(query, vector)) for vector in vectors[len(texts):]] for query in vectors[:len(texts)]]


@dataclass(frozen=True)
class Match:
    block: Block
    lexical: float
    semantic: float


def match_blocks(text, blocks, semantic=()):
    query = words(text)
    return [Match(block, lexical(query, words(block.data["text"])), semantic[index] if semantic else 0.)
            for index, block in enumerate(blocks)]


@dataclass(frozen=True)
class RankedSegment:
    id: str
    score: float
    text_score: float
    semantic: bool


def rank_segments(ctx, matches, semantic_min):
    state = ctx["snapshot"]
    cursor_order = next((segment["order"] for segment in ctx["plan"]["segments"]
                         if segment["id"] == state["cursor"]), -2)
    scores = {}
    for match in matches:
        segment = match.block.segment
        text_score = max(match.lexical, match.semantic if match.semantic >= semantic_min else 0.)
        same_speaker = state["identity_state"] == "ACTIVE" and state["active_speaker"] == segment["speaker_id"]
        score = (.80 * text_score + .08 * same_speaker + .07 * (state["slide_id"] in segment["slide_ids"])
                 + .05 * (abs(segment["order"] - cursor_order) <= 1))
        ranked = RankedSegment(segment["id"], min(1., score), text_score, text_score > match.lexical)
        if ranked.id not in scores or scores[ranked.id].score < ranked.score:
            scores[ranked.id] = ranked
    ranked = sorted(scores.values(), key=lambda match: (-match.score, match.id))
    if not ranked:
        return None, 0.
    # Compare the best local result against the best global alternative as well.
    return ranked[0], ranked[0].score - (ranked[1].score if len(ranked) > 1 else 0.)
