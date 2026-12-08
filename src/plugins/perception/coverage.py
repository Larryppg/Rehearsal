"""Claim suggestions restricted to the confirmed speaker and selected segment."""

from collections import Counter
import re

from .matching import MAX_TEXT, MAX_TOKENS, normalized, words


NEGATIONS = re.compile(
    r"[不没無无未非否]|\b(?:not|no|never|without|cannot|neither|nor|nicht|kein\w*|jamais|sans|pas|nunca|sin)\b"
    r"|n['’]t\b", re.I,
)
NUMBERS = re.compile(
    r"(?<![\d.,])[+\-−]?\d+(?:[.,]\d+)*(?:\s*[%‰])?|[零〇一二两兩三四五六七八九十百千万億亿点點]+"
    r"|\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|teen|hundred|thousand|million|billion)\b",
    re.I,
)


def _markers(pattern, text):
    return Counter(re.sub(r"\s+", "", hit).replace("−", "-") for hit in pattern.findall(normalized(text)))


def claim_suggestions(chunk, ctx, matches, top, semantic_min):
    state = ctx["snapshot"]
    if state["identity_state"] != "ACTIVE" or state["track_state"] not in {"TRACKING", "RECOVER"}:
        return []
    if top is not None and top.id != state["cursor"] and top.text_score >= .75:
        # A localization candidate cannot make skipped claims count as spoken.
        return []
    text = chunk["text"]
    transcript = words(text)
    claims = {claim["id"]: claim for claim in ctx["plan"]["claims"]}
    output = []
    for match in matches:
        segment, block = match.block.segment, match.block.data
        claim_id = block["claim_id"]
        if claim_id not in claims or segment["id"] != state["cursor"] or segment["speaker_id"] != state["active_speaker"]:
            continue
        score = max(match.lexical, match.semantic)
        if score < .52:
            continue
        target = words(block["text"])
        required = claims[claim_id]["critical_tokens"]
        normalized_text = normalized(text)
        critical_ok = all(_contains_token(token, normalized_text) for token in required)
        changed = any(_markers(pattern, block["text"]) != _markers(pattern, text) for pattern in (NEGATIONS, NUMBERS))
        oversized = max(len(text), len(block["text"])) > MAX_TEXT or max(len(transcript), len(target)) >= MAX_TOKENS
        if changed or not critical_ok or oversized or text.lstrip().startswith(('"', '“', "'", '「')):
            status, reason = "UNCERTAIN", "claim_markers_or_context_uncertain"
        elif target == transcript and len(target) >= 5:
            status, reason = "COVERED", "claim_full_final_match"
        elif match.semantic >= semantic_min:
            status, reason = "PARTIAL", "claim_possible_paraphrase"
        else:
            status, reason = "UNCERTAIN", "claim_incomplete_evidence"
        previous = state["coverage"].get(claim_id, {})
        if previous.get("status") == "COVERED":
            if status != "COVERED" or chunk["chunk_id"] in previous["evidence_chunk_ids"]:
                continue
            reason = "claim_repeated_with_new_final"
        output.append((claim_id, status, score, reason))
    return output


def _contains_token(token, text):
    needle = normalized(token).strip()
    if not needle:
        return False
    if needle.isascii():
        return re.search(r"(?<!\w)" + re.escape(needle) + r"(?!\w)", text) is not None
    return needle in text
