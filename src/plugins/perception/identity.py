"""Identity evidence from independent finals, handoffs and optional local voice."""

import re

from .matching import MAX_TEXT, normalized


INTRO = re.compile(r"^(?:大家好[，,\s]*|(?:hello|hi)[,\s]+)?(?:我是|我叫|i am\s+|i['’]m\s+|je suis\s+|soy\s+)")
HANDOFF = re.compile(r"^(?:接下来(?:请|由)|下面(?:请|由)|(?:now\s+)?over to\s+|next speaker\s*[:,]?\s*|now\s+)")


def _mentions(members, text):
    result = set()
    for member in members:
        for alias in (member["display_name"], *member["aliases"]):
            label = normalized(alias).strip()
            if not label:
                continue
            end = r"(?!\w)" if label[-1].isascii() and label[-1].isalnum() else ""
            if re.match(re.escape(label) + end, text):
                result.add(member["id"])
    return result


def handoff(text, ctx):
    text = normalized(text[:MAX_TEXT]).strip()
    state = ctx["snapshot"]
    routes = [item for item in ctx["plan"]["handoffs"] if item["from_id"] == state["active_speaker"]]
    if text.startswith(('"', "'", "“", "‘", "「", "『")):
        return set()
    match = HANDOFF.match(text)
    if match:
        return _mentions(ctx["plan"]["members"], text[match.end():].strip()) - {state["active_speaker"]}
    return {item["to_id"] for item in routes
            if any(normalized(anchor).strip() == text.rstrip(".。！!") for anchor in item["anchors"] if anchor.strip())}


def _signals(text, matches, ctx, semantic_min):
    text = normalized(text[:MAX_TEXT]).strip()
    intro = INTRO.match(text)
    named = _mentions(ctx["plan"]["members"], text[intro.end():].strip()) if intro else set()
    by_member = {}
    for match in matches:
        speaker = match.block.segment["speaker_id"]
        support = max(match.lexical, match.semantic if match.semantic >= semantic_min else 0.)
        by_member[speaker] = max(by_member.get(speaker, 0.), support)
    return named, by_member


def identity_candidate(chunk, prior, matches, prior_matches, ctx, voice, semantic_min):
    plan, state = ctx["plan"], ctx["snapshot"]
    text = chunk["text"]
    invited = handoff(text, ctx)
    if invited:
        return None, 0., 0., "handoff_waiting_for_next_final", None
    if voice is not None and voice.candidate_id is None:
        return None, voice.score, voice.margin, "voice_unknown", None
    names, text_scores = _signals(text, matches, ctx, semantic_min)
    claimed = next(iter(names)) if len(names) == 1 else None
    voice_id = voice.candidate_id if voice is not None else None
    leaders = {member for member, score in text_scores.items() if score >= .86}
    if (len(names) > 1 or claimed and voice_id and claimed != voice_id
            or len(leaders) == 1 and (claimed or voice_id) and (claimed or voice_id) not in leaders):
        return None, 0., 0., "identity_conflict", None

    active = state["active_speaker"]
    previous_handoff = handoff(prior["text"], ctx) if prior is not None else set()
    previous_names, previous_text = _signals(prior["text"], prior_matches, ctx, semantic_min) if prior else (set(), {})
    expected = previous_handoff | {route["to_id"] for route in plan["handoffs"] if route["from_id"] == active}
    pages = {segment["speaker_id"] for segment in plan["segments"] if state["slide_id"] in segment["slide_ids"]}
    scores = []
    for member in plan["members"]:
        key = member["id"]
        structural = .10 * (key in pages) + .10 * (key in expected)
        text_score = text_scores.get(key, 0.)
        score = .45 * text_score + .35 * (key == claimed) + structural
        if voice is not None:
            score = .68 * score + .32 * voice.score * (key == voice_id)
        if key == active and state["identity_state"] == "ACTIVE" and text_score >= .86 and not (claimed or voice_id):
            score = max(score, .65 + .18 * text_score)
        scores.append((min(1., score), key))
    if not scores:
        return None, 0., 0., "identity_uncertain", None
    scores.sort(reverse=True)
    score, candidate = scores[0]
    margin = score - (scores[1][0] if len(scores) > 1 else 0.)
    if score < .65 or margin < .15:
        return None, score, margin, "identity_uncertain", None

    if candidate == active and state["identity_state"] == "ACTIVE":
        return candidate, score, margin, "identity_matches_current", None
    contextual_support = text_scores.get(candidate, 0.) >= .65 or candidate in pages
    intro_after_handoff = claimed == candidate and previous_handoff == {candidate} and contextual_support
    independent_prior = not previous_handoff and (
        previous_names == {candidate} or previous_text.get(candidate, 0.) >= .82
        and all(value < .72 for key, value in previous_text.items() if key != candidate)
    )
    if prior is not None and (intro_after_handoff or independent_prior):
        return candidate, score, margin, "identity_supported_by_distinct_finals", prior
    return None, score, margin, "identity_waiting_for_distinct_final", None
