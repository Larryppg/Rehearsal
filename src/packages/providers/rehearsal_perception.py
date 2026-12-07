"""Deterministic lexical alignment, handoff evidence and claim matching."""
from collections import Counter, deque
from dataclasses import dataclass, field
import re
from unicodedata import normalize

from rehearsal_compiler import _UNITS

NEGATION = frozenset({"不", "没", "无", "未", "非", "否", "not", "no", "never", "without", "cannot"})
HANDOFF = re.compile(r"(?:接下来(?:请|由)|下面(?:请|由)|交给|now\s+|next\s+|over to\s+)")
INTRO = re.compile(r"^(?:大家好[，,\s]*|hello[,\s]*|hi[,\s]*)?(?:我是|我叫|i am\s+|i'm\s+|this is\s+)")


def tokens(text: str) -> tuple[str, ...]:
    return tuple(part.group(0) for part in _UNITS.finditer(normalize("NFKC", text).casefold()))


def pattern_mask(words: tuple[str, ...]) -> dict[str, int]:
    masks: dict[str, int] = {}
    for index, word in enumerate(words):
        masks[word] = masks.get(word, 0) | (1 << index)
    return masks


def edit_distance(size: int, masks: dict[str, int], variant: tuple[str, ...]) -> int:
    positive = -1
    negative = 0
    score = size
    high = 1 << (size - 1)
    for token in variant:
        eq = masks.get(token, 0)
        vertical = eq | negative
        horizontal = (((eq & positive) + positive) ^ positive) | eq
        plus = negative | ~(horizontal | positive)
        minus = positive & horizontal
        score += bool(plus & high) - bool(minus & high)
        plus = (plus << 1) | 1
        minus <<= 1
        positive = minus | ~(vertical | plus)
        negative = plus & vertical
    return score


def grams(values: tuple[str, ...]):
    return Counter(zip(values, values[1:])) if len(values) > 1 else Counter(values)


def similarity(speech: tuple[str, ...], text: tuple[str, ...]) -> float:
    if not speech or not text:
        return 0.0
    if len(speech) <= len(text) and any(text[i:i + len(speech)] == speech
                                        for i in range(len(text) - len(speech) + 1)):
        return 1.0
    speech_set = set(speech)
    if not speech_set.intersection(text):
        return 0.0
    masks = pattern_mask(speech)
    speech_grams = grams(speech)
    best = 0.0
    width = len(speech)
    minimum = max(1, (3 * width + 3) // 4)
    maximum = min(len(text), 5 * width // 4)
    # A very short block can remain a candidate, but cannot generate a strong match.
    sizes = range(minimum, maximum + 1) if minimum <= maximum else (len(text),)
    candidates = set()
    for start in range(len(text) - min(sizes) + 1):
        if not speech_set.intersection(text[start:start + minimum]):
            continue
        for size in sizes:
            if start + size <= len(text):
                candidates.add(text[start:start + size])
        if len(candidates) >= 3000:
            break
    for span in candidates:
        lexical = 1 - edit_distance(width, masks, span) / max(width, len(span))
        span_grams = grams(span)
        overlap = sum((speech_grams & span_grams).values())
        f1 = 2 * overlap / (sum(speech_grams.values()) + sum(span_grams.values()))
        best = max(best, .6 * lexical + .4 * f1)
    return best


@dataclass
class Match:
    segment: dict
    lex: float
    score: float
    margin: float = 0.0


def rank(plan: dict, state: dict, words: tuple[str, ...]) -> list[Match]:
    cursor = next((segment["order"] for segment in plan["segments"] if segment["id"] == state["cursor"]), -2)
    ranked = []
    for segment in plan["segments"]:
        variant = next(variant for variant in segment["variants"]
                       if variant["id"] == state["selected_variants"][segment["id"]])
        lex = max((similarity(words, tokens(block["text"])) for block in variant["blocks"]), default=0)
        score = .80 * lex + .08 * (state["identity_state"] == "ACTIVE" and state["active_speaker"] == segment["speaker_id"])
        score += .07 * (state["slide_id"] in segment["slide_ids"]) + .05 * (abs(segment["order"] - cursor) <= 1)
        ranked.append(Match(segment, lex, score))
    ranked.sort(key=lambda item: (-item.score, item.segment["order"], item.segment["id"]))
    if ranked:
        ranked[0].margin = ranked[0].score - (ranked[1].score if len(ranked) > 1 else 0)
    return ranked


def mentioned_members(plan: dict, text: str, start: int = 0, *, at_start: bool = False) -> set[str]:
    text = text[start:].strip()
    found = set()
    for member in plan["members"]:
        for alias in (member["display_name"], *member["aliases"]):
            label = normalize("NFKC", alias).casefold().strip()
            if not label:
                continue
            left = "^" if at_start else r"(?<![a-z0-9])" if label[0].isascii() and label[0].isalnum() else ""
            right = r"(?![a-z0-9])" if label[-1].isascii() and label[-1].isalnum() else ""
            if re.search(left + re.escape(label) + right, text):
                found.add(member["id"])
    return found


def claim_status(block: dict, claim: dict, words: tuple[str, ...]) -> str | None:
    expected = tokens(block["text"])
    if not expected or not words:
        return None
    pairs = [i for i in range(len(words) - len(expected) + 1) if words[i:i + len(expected)] == expected]
    if pairs and len(expected) >= 5:
        required = [tokens(item) for item in claim["critical_tokens"]]
        if all(len(needle) and any(expected[i:i + len(needle)] == needle
                                  for i in range(len(expected) - len(needle) + 1)) for needle in required):
            if any(not (NEGATION & set(words[max(0, i - 4):i])) for i in pairs):
                return "COVERED"
            return "UNCERTAIN"
    lex = similarity(words, expected)
    if lex < .55:
        return None
    numbers = lambda values: {word for word in values if word[0].isascii() and word[0].isdigit()}
    if (NEGATION & set(expected)) != (NEGATION & set(words)) or numbers(expected) != numbers(words):
        return "UNCERTAIN"
    return "PARTIAL"


@dataclass
class Perception:
    epoch: int | None = None
    lock_until: int = 0
    recent: deque = field(default_factory=lambda: deque(maxlen=2))
    last_candidate: str | None = None
    consecutive: int = 0
    unconfirmed_chunks: int = 0
    unconfirmed_ms: int = 0
    handoff_ms: int | None = None
    identity_candidate: str | None = None
    speaker_streak: int = 0
    speaker_candidate: str | None = None

    def reset(self) -> None:
        self.recent.clear()
        self.last_candidate = None
        self.consecutive = 0
        self.unconfirmed_chunks = 0
        self.unconfirmed_ms = 0
        self.identity_candidate = None
        self.handoff_ms = None
        self.speaker_streak = 0
        self.speaker_candidate = None

    def identity(self, tx, plan: dict, chunk: dict, ranked: list[Match]) -> bool:
        state = tx.state
        if state["elapsed_ms"] < self.lock_until:
            return False
        text = normalize("NFKC", chunk["text"]).strip().casefold()
        invitation = HANDOFF.search(text)
        if invitation and not text.startswith(('"', '“', "'")):
            choices = mentioned_members(plan, text, invitation.end()) - {state["active_speaker"]}
            if len(choices) == 1:
                self.identity_candidate = candidate = next(iter(choices))
                self.handoff_ms = state["elapsed_ms"]
                self.speaker_streak = 0
                self.recent.clear()
                tx.emit("identity.changed", identity_state="HANDOFF", candidate_id=candidate, reason="听到交接提示")
                return True

        introduction = INTRO.search(text)
        introductions = mentioned_members(plan, text, introduction.end(), at_start=True) if introduction else set()
        per_member = {}
        for member in plan["members"]:
            key = member["id"]
            own = [match for match in ranked if match.segment["speaker_id"] == key]
            lex = max((match.lex for match in own), default=0.0)
            page = any(state["slide_id"] in match.segment["slide_ids"] for match in own)
            upcoming = self.identity_candidate == key or any(
                handoff["from_id"] == state["active_speaker"] and handoff["to_id"] == key
                for handoff in plan["handoffs"]
            )
            confident_name = introductions == {key}
            score = .45 * lex + .35 * confident_name + .10 * page + .10 * upcoming
            per_member[key] = (score, lex, page, confident_name, upcoming)
        key, (score, lex, page, named, upcoming) = max(per_member.items(), key=lambda item: item[1][0])
        margin = score - max((item[0] for person, item in per_member.items() if key != person), default=0)
        immediate = named and self.identity_candidate == key and (lex >= .55 or page)
        if key != state["active_speaker"] or state["identity_state"] != "ACTIVE":
            if score >= .65 and margin >= .15 and (lex >= .65 or named):
                self.speaker_streak = self.speaker_streak + 1 if self.speaker_candidate == key else 1
                self.speaker_candidate = key
            else:
                self.speaker_streak = 0
                self.speaker_candidate = None
            if immediate or self.speaker_streak >= 2:
                self.reset()
                tx.emit("speaker.changed", speaker_id=key, identity_state="ACTIVE",
                        reason="后续发言与身份线索吻合", evidence_chunk_ids=[chunk["chunk_id"]])
                return False
            if self.handoff_ms is not None and state["elapsed_ms"] - self.handoff_ms >= 10000:
                self.reset()
                tx.emit("identity.changed", identity_state="UNKNOWN", candidate_id=None, reason="等待主持确认身份")
            elif self.speaker_streak == 1:
                tx.emit("identity.changed", identity_state="VERIFY", candidate_id=key, reason="等待后续身份线索")
        return False

    def observe(self, tx, plan: dict, chunk: dict) -> None:
        if self.epoch != chunk["epoch"]:
            self.reset()
            self.epoch = chunk["epoch"]
        state = tx.state
        words = tokens(chunk["text"])
        if state["track_state"] == "MANUAL" or not words:
            tx.emit("speech.final", chunk=chunk, confirmed_speaker=state["active_speaker"]
                    if state["identity_state"] == "ACTIVE" else None)
            return
        ranked = rank(plan, state, words)
        handoff = self.identity(tx, plan, chunk, ranked)
        state = tx.state
        speaker = state["active_speaker"] if state["identity_state"] == "ACTIVE" else None
        tx.emit("speech.final", chunk=chunk, confirmed_speaker=speaker)
        if handoff or speaker is None:
            return

        if self.recent and chunk["end_ms"] - self.recent[-1][0]["start_ms"] > 12000:
            self.recent.clear()
        self.recent.append((chunk, words))
        combined = tuple(word for _, items in self.recent for word in items)
        # Score both the independent final and the short same-speaker evidence window.
        ranked = rank(plan, tx.state, words)
        if len(self.recent) == 2 and (not ranked or ranked[0].score < .88):
            window = rank(plan, tx.state, combined)
            if window and (not ranked or window[0].score > ranked[0].score):
                ranked = window
        match = ranked[0] if ranked else None
        confirmed = False
        if match and match.segment["speaker_id"] == speaker:
            key = match.segment["id"]
            steady = match.score >= .72 and match.margin >= .12 and match.lex >= .65
            self.consecutive = (self.consecutive + 1 if self.last_candidate == key else 1) if steady else 0
            self.last_candidate = key
            confirmed = self.consecutive >= 2 or (
                len(words) >= 5 and match.score >= .88 and match.margin >= .18 and match.lex >= .85
            )
            if confirmed and (key != state["cursor"] or state["track_state"] != "TRACKING"):
                evidence = [part["chunk_id"] for part, _ in self.recent]
                started = list(state["started_segments"])
                if key not in started:
                    started.append(key)
                seen = "RECOVER" if state["track_state"] == "OFF_SCRIPT" else "TRACKING"
                tx.emit("cursor.changed", segment_id=key, started_segments=started,
                        track_state=seen, reason="识别文本与段落匹配", evidence_chunk_ids=evidence)
        if not confirmed:
            self.unconfirmed_chunks += 1
            self.unconfirmed_ms += chunk["active_speech_ms"]
            target = "OFF_SCRIPT" if self.unconfirmed_chunks >= 3 or self.unconfirmed_ms >= 8000 else "UNCERTAIN"
            if tx.state["track_state"] != target:
                tx.emit("tracking.changed", track_state=target, reason="当前未找到可靠的讲稿位置")
            return
        self.unconfirmed_chunks = self.unconfirmed_ms = 0
        segment = match.segment
        variant = next(item for item in segment["variants"]
                       if item["id"] == tx.state["selected_variants"][segment["id"]])
        claims = {claim["id"]: claim for claim in plan["claims"]}
        for block in variant["blocks"]:
            key = block["claim_id"]
            if not key:
                continue
            status = claim_status(block, claims[key], words)
            evidence = [chunk["chunk_id"]]
            if status != "COVERED" and combined != words:
                merged_status = claim_status(block, claims[key], combined)
                if merged_status == "COVERED":
                    status = merged_status
                    evidence = [part["chunk_id"] for part, _ in self.recent]
            previous = tx.state["coverage"][key]
            if status is None or (previous["status"] == "COVERED" and status != "COVERED"):
                continue
            joint = list(dict.fromkeys(previous["evidence_chunk_ids"] + evidence))[-24:]
            if joint == previous["evidence_chunk_ids"] and previous["status"] == status:
                continue
            tx.emit("coverage.changed", claim_id=key, record={"status": status, "actor_id": None,
                    "reason": "识别文本与论点核对", "evidence_chunk_ids": joint})
