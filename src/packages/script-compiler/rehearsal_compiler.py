"""Compile, review, and freeze a manually authored PlanRevision."""

from copy import deepcopy
from math import isfinite
import re
from unicodedata import normalize

from src.packages.contracts import DOC, ContractError, validate

_UNITS = re.compile(
    r"(?P<zh>[\u3007\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
    r"\U00020000-\U0002a6df\U0002a700-\U0002ee5f\U0002f800-\U0002fa1f"
    r"\U00030000-\U000323af])|(?P<en>[0-9]+\.[0-9]+|[a-zA-Z0-9]+)"
)


def count_units(text: str) -> dict[str, int]:
    """Count Han characters and English alphanumeric tokens after NFKC."""
    units = {"zh": 0, "en": 0}
    for unit in _UNITS.finditer(normalize("NFKC", text)):
        units[unit.lastgroup] += 1
    return units


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError("CONSTRAINT_VIOLATION", message)


def _index(items: list[DOC], label: str) -> dict[str, DOC]:
    result = {item["id"]: item for item in items}
    _require(len(result) == len(items), f"Duplicate {label} ID")
    return result


def _normalized(text: str) -> str:
    return normalize("NFKC", text).casefold().strip()


def _variants(plan: DOC) -> list[DOC]:
    return [variant for segment in plan["segments"] for variant in segment["variants"]]


def _validate_members(plan: DOC) -> dict[str, DOC]:
    members = _index(plan["members"], "member")
    _require(sum(member["target_ms"] for member in members.values()) == plan["total_ms"],
             "The sum of target budgets must match the plan duration")
    names = set()
    for index, member in enumerate(plan["members"]):
        path = f"members[{index}]"
        _require(member["min_ms"] <= member["target_ms"],
                 f"{path} minimum budget exceeds target budget")
        _require(all(isfinite(rate) for field in ("pace_prior", "comfortable_max")
                     for rate in member[field].values()), f"{path} requires finite pace values")
        aliases = {_normalized(alias) for alias in member["aliases"]}
        labels = aliases | {_normalized(member["display_name"])}
        _require("" not in labels, f"{path} contains an empty name or alias")
        _require(len(aliases) == len(member["aliases"]) and not names.intersection(labels),
                 f"{path} contains an ambiguous name or alias")
        names.update(labels)
    return members


def _contains_critical_token(text: str, token: str) -> bool:
    if not token:
        return False
    left = r"(?<![a-z0-9])" if re.match(r"[a-z0-9]", token) else ""
    right = r"(?![a-z0-9])" if re.search(r"[a-z0-9]$", token) else ""
    if token[0].isascii() and token[0].isdigit():
        left += r"(?<![0-9]\.)(?<![-−])"
    if token[-1].isascii() and token[-1].isdigit():
        right += r"(?!\.[0-9])"
    return re.search(left + re.escape(token) + right, text) is not None


def _validate_variant(variant: DOC, claims: dict[str, DOC], own_claims: set[str],
                      path: str) -> dict[str, int]:
    _index(variant["blocks"], f"{path} block")
    positions = {}
    for index, block in enumerate(variant["blocks"]):
        location = f"{path}.blocks[{index}]"
        _require(bool(block["text"].strip()), f"{location} has empty block text")
        _require(block["units"] == count_units(block["text"]),
                 f"{location} units do not match the script text")
        claim_id = block["claim_id"]
        if claim_id is None:
            continue
        _require(claim_id in own_claims, f"{location} references a claim outside the segment")
        _require(claim_id not in positions, f"{location} repeats a claim in the same variant")
        positions[claim_id] = index

    if variant["kind"] == "full":
        _require(bool(variant["blocks"]), f"{path} has an empty full script")
        _require(positions.keys() == own_claims, f"{path} full script must include every claim")
    if variant["kind"] == "skip":
        _require(not positions, f"{path} skip script may only contain transition blocks")

    reviewed = variant["status"] != "DRAFT"
    _require((variant["reviewed_by"] is not None) == reviewed
             and (variant["reviewed_at"] is not None) == reviewed,
             f"{path} requires consistent review metadata")

    if variant["status"] != "APPROVED":
        return positions

    mandatory = {claim_id for claim_id in own_claims if claims[claim_id]["mandatory"]}
    _require(mandatory <= positions.keys(), f"{path} omits a mandatory claim")
    for claim_id, index in positions.items():
        claim = claims[claim_id]
        text = _normalized(variant["blocks"][index]["text"])
        _require(all(_contains_critical_token(text, _normalized(token))
                     for token in claim["critical_tokens"]),
                 f"{path}.blocks[{index}] omits or changes a critical token")
        _require(all(positions.get(required, index) < index
                     for required in claim["requires"] if required in own_claims),
                 f"{path}.blocks[{index}] needs an earlier prerequisite")
    return positions


def validate_plan(plan: DOC) -> None:
    """Check the v1 shape and the plan's cross-field invariants."""
    validate("PlanRevision", plan)
    members = _validate_members(plan)
    slides = _index(plan["slides"], "slide")
    claims = _index(plan["claims"], "claim")
    segments = _index(plan["segments"], "segment")
    _index(_variants(plan), "variant")

    positions = {}
    for index, segment in enumerate(plan["segments"]):
        path = f"segments[{index}]"
        _require(segment["order"] == index, f"{path} segment order must match the plan order")
        _require(segment["speaker_id"] in members, f"{path} references an unknown speaker")
        _require(all(slide_id in slides for slide_id in segment["slide_ids"]),
                 f"{path} references an unknown slide")
        _require(len(set(segment["slide_ids"])) == len(segment["slide_ids"]),
                 f"{path} repeats a slide reference")

        own_claims = set(segment["claim_ids"])
        _require(len(own_claims) == len(segment["claim_ids"]), f"{path} repeats a claim reference")
        _require(own_claims <= claims.keys(), f"{path} references an unknown claim")
        _require(not own_claims.intersection(positions), f"{path} claim belongs to multiple segments")

        full = [variant for variant in segment["variants"] if variant["kind"] == "full"]
        _require(len(full) == 1, f"{path} requires exactly one full script")
        if plan["status"] == "FROZEN":
            _require(full[0]["status"] == "APPROVED", f"{path} requires an approved full script")
        for variant_index, variant in enumerate(segment["variants"]):
            block_positions = _validate_variant(
                variant, claims, own_claims, f"{path}.variants[{variant_index}]",
            )
            if variant["kind"] == "full":
                positions.update((claim_id, (index, block)) for claim_id, block in block_positions.items())

    _require(positions.keys() == claims.keys(), "Every claim must belong to one segment")
    for index, claim in enumerate(plan["claims"]):
        path = f"claims[{index}]"
        _require(bool(claim["text"].strip()), f"{path} contains an empty claim")
        _require(all(token.strip() for token in claim["critical_tokens"]),
                 f"{path} contains an empty critical token")
        prerequisites = set(claim["requires"])
        _require(len(prerequisites) == len(claim["requires"]),
                 f"{path} repeats a prerequisite")
        _require(prerequisites <= claims.keys(), f"{path} has an unknown prerequisite")
        _require(all(positions[required] < positions[claim["id"]] for required in prerequisites),
                 f"{path} requires an earlier prerequisite")
        evidence = claim["evidence_ref"]
        if evidence and evidence.startswith("slide:"):
            _require(evidence.removeprefix("slide:") in slides, f"{path} references an unknown slide")

    for index, handoff in enumerate(plan["handoffs"]):
        path = f"handoffs[{index}]"
        _require(handoff["from_id"] in members and handoff["to_id"] in members,
                 f"{path} references an unknown speaker")
        _require(handoff["from_id"] != handoff["to_id"], f"{path} must transfer to another speaker")
        target = segments.get(handoff["next_segment_id"])
        _require(target is not None and target["speaker_id"] == handoff["to_id"],
                 f"{path} handoff target must belong to the receiving speaker")


def prepare_draft(plan: DOC) -> DOC:
    """Recompute units and clear client-supplied review metadata."""
    validate("PlanRevision", plan)
    _require(plan["status"] == "DRAFT", "A new plan must be submitted as a draft")
    draft = deepcopy(plan)
    for variant in _variants(draft):
        variant.update(status="DRAFT", reviewed_by=None, reviewed_at=None)
        for block in variant["blocks"]:
            block["units"] = count_units(block["text"])
    validate_plan(draft)
    return draft


def review_plan(plan: DOC, variant_ids: list[str], actor_id: str, reviewed_at: str) -> DOC:
    """Record explicit approvals on a stored draft using server-supplied actor and time."""
    validate_plan(plan)
    _require(plan["status"] != "FROZEN", "A frozen plan cannot be reviewed")
    _require(isinstance(variant_ids, list) and bool(variant_ids), "Select at least one variant")
    for variant_id in variant_ids:
        validate("Id", variant_id)
    validate("Id", actor_id)

    reviewed = deepcopy(plan)
    variants = _index(_variants(reviewed), "variant")
    selected = set(variant_ids)
    _require(len(selected) == len(variant_ids), "The review repeats a variant")
    _require(selected <= variants.keys(), "The review contains an unknown variant")
    for variant_id in variant_ids:
        variant = variants[variant_id]
        _require(variant["status"] != "REJECTED", "Revise a rejected variant before approving it")
        if variant["status"] == "DRAFT":
            variant.update(status="APPROVED", reviewed_by=actor_id, reviewed_at=reviewed_at)
    reviewed["status"] = "REVIEW"
    validate_plan(reviewed)
    return reviewed


def freeze_plan(plan: DOC) -> DOC:
    """Freeze an approved full plan without altering the input revision."""
    validate("PlanRevision", plan)
    _require(plan["status"] != "FROZEN", "The plan is already frozen")
    frozen = deepcopy(plan)
    frozen["status"] = "FROZEN"
    validate_plan(frozen)
    return frozen
