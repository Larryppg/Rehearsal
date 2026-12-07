"""Bounded search for approved variants and a feasible allocation of time."""
from dataclasses import dataclass
import math
from time import perf_counter

from rehearsal_eta import HANDOFF_MS, block_units, speech_ms


@dataclass(frozen=True)
class Option:
    segment: str
    member: str
    variant: str
    claims: tuple[str, ...]
    milliseconds: int
    loss: int
    penalty: float = 0.0
    acceleration: float = 1.0


@dataclass(frozen=True)
class Candidate:
    options: tuple[Option, ...]
    budget: dict[str, int]
    reserve: int
    minimums: dict[str, int]

    @property
    def duration(self) -> int:
        return sum(option.milliseconds for option in self.options)


@dataclass(frozen=True)
class SearchResult:
    status: str
    candidate: Candidate | None
    min_required_ms: int | None
    complete: bool


def rounded(ms: float) -> int:
    return math.ceil(ms / 1000) * 1000


def allocate(used: dict, minimum: dict, target: dict, costs: dict,
             active: list[str], total_ms: int, last_member: str | None) -> tuple[dict, int] | None:
    budget = {key: used[key] + costs.get(key, 0) for key in used}
    for key in active:
        budget[key] = max(minimum[key], budget[key])
    left = total_ms - sum(budget.values())
    if left < 0:
        return None
    goals = sorted(active, key=lambda key: -(target[key] - budget[key]))
    for key in goals:
        amount = min(left, max(0, target[key] - budget[key]))
        budget[key] += amount
        left -= amount
    if last_member:
        budget[last_member] += left
        left = 0
    return budget, left


def search(rows: list[list[Option]], *, total_ms: int, elapsed_ms: int, used: dict,
           minimum: dict, target: dict, baseline: dict, required: set[str],
           covered: set[str], prerequisites: dict[str, tuple[str, ...]],
           limit: int = 100000, seconds: float = .25, compare_budget: dict | None = None) -> SearchResult:
    if sum(used.values()) != elapsed_ms or not all(set(dependencies) <= prerequisites.keys()
                                                   for dependencies in prerequisites.values()):
        raise ValueError("Invalid schedule inputs")
    if any(not choices for choices in rows):
        return SearchResult("INFEASIBLE", None, None, True)
    if len(rows) >= 900:
        return SearchResult("UNKNOWN", None, None, False)
    ends = perf_counter() + seconds
    visited = 0
    complete = True
    best: Candidate | None = None
    best_key = None
    least: int | None = None
    rows = [sorted(choices, key=lambda option: (option.loss, option.penalty, option.variant, option.milliseconds))
            for choices in rows]
    active = list(dict.fromkeys(choices[0].member for choices in rows))
    last_member = rows[-1][0].member if rows else None
    fill_order = [member for member in used if member in active]
    suffix_loss = [0] * (len(rows) + 1)
    suffix_duration = [0] * (len(rows) + 1)
    comparison = target if compare_budget is None else compare_budget
    for index in reversed(range(len(rows))):
        suffix_loss[index] = suffix_loss[index + 1] + rows[index][0].loss
        suffix_duration[index] = suffix_duration[index + 1] + min(option.milliseconds for option in rows[index])

    def visit(index: int, known: set[str], costs: dict[str, int],
              path: tuple[Option, ...], loss: int, penalty: float):
        nonlocal visited, complete, best, best_key, least
        if visited >= limit or perf_counter() >= ends:
            complete = False
            return
        visited += 1
        duration = sum(costs.values())
        if best_key is not None and loss + suffix_loss[index] > best_key[0] and (
            least is not None and duration + suffix_duration[index] >= least
        ):
            return
        if index == len(rows):
            if not required <= known:
                return
            least = duration if least is None else min(least, duration)
            allocation = allocate(used, minimum, target, costs, fill_order, total_ms, last_member)
            if allocation is None:
                return
            budget, reserve = allocation
            changes = sum(baseline.get(option.segment) != option.variant for option in path)
            key = (loss, penalty, changes * 1000 + sum(abs(comparison[actor] - value) for actor, value in budget.items()),
                   tuple((option.segment, option.variant) for option in sorted(path, key=lambda item: item.segment)))
            if best_key is None or key < best_key:
                best_key = key
                best = Candidate(path, budget, reserve, {
                    actor: max(minimum[actor], used[actor] + costs.get(actor, 0)) for actor in active
                })
            return

        for option in rows[index]:
            before = set(known)
            for claim in option.claims:
                if claim not in before and not set(prerequisites[claim]) <= before:
                    break
                before.add(claim)
            else:
                visit(index + 1, before, {**costs, option.member: costs.get(option.member, 0) + option.milliseconds},
                      (*path, option), loss + option.loss, penalty + option.penalty)
                if not complete:
                    break

    visit(0, covered, {}, (), 0, 0)
    return SearchResult("FEASIBLE" if best else "INFEASIBLE" if complete else "UNKNOWN",
                        best, least if complete else None, complete)


def options_for(plan: dict, state: dict, segments: list[dict], rate) -> list[list[Option]]:
    covered = {key for key, record in state["coverage"].items() if record["status"] == "COVERED"}
    claims = {claim["id"]: claim for claim in plan["claims"]}
    members = {member["id"]: member for member in plan["members"]}
    owner = state["active_speaker"]
    rows = []
    for segment in segments:
        key, member_id = segment["id"], segment["speaker_id"]
        member = members[member_id]
        current, pause = rate(member)
        comfortable = member["comfortable_max"]
        base = {lang: min(comfortable[lang], current[lang]) for lang in comfortable}
        maximum = min(1.15, *(comfortable[lang] / pace for lang, pace in base.items()))
        handoff = HANDOFF_MS if owner is not None and owner != member_id else 0
        owner = member_id
        row = []
        for variant in segment["variants"]:
            if variant["status"] != "APPROVED" or (
                key in state["started_segments"] and variant["id"] != state["selected_variants"][key]
            ):
                continue
            delivered = tuple(block["claim_id"] for block in variant["blocks"] if block["claim_id"] is not None)
            missing = set(segment["claim_ids"]) - covered - set(delivered)
            if any(claims[claim]["mandatory"] for claim in missing):
                continue
            loss = sum(claims[claim]["weight"] for claim in missing)
            units = block_units(variant, covered)
            seen_cost = set()
            for factor in sorted({1.0, min(1.1, maximum), maximum} if sum(units.values()) else {1.0}):
                pace = {lang: value * factor for lang, value in base.items()}
                cost = rounded(speech_ms(units, pace) * (1 + pause) + handoff)
                if cost not in seen_cost:
                    row.append(Option(key, member_id, variant["id"], delivered, cost, loss, factor - 1, factor))
                    seen_cost.add(cost)
        rows.append(row)
    return rows
