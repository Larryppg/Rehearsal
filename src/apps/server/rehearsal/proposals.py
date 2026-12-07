"""Review and apply a proposed change against the current session."""
from uuid import uuid4

from rehearsal_core import PENDING, Principal, Transition, require
from src.packages.contracts import DOC

from .security import member_actor


def available_segments(plan: DOC, state: DOC) -> list[DOC]:
    cursor = next((segment["order"] for segment in plan["segments"] if segment["id"] == state["cursor"]), -1)
    return [segment for segment in plan["segments"] if segment["id"] == state["cursor"]
            or (segment["order"] > cursor and segment["id"] not in state["started_segments"])]


def chosen_variants(plan: DOC, selected: dict[str, str]) -> dict[str, DOC]:
    require(set(selected) == {segment["id"] for segment in plan["segments"]},
            "CONSTRAINT_VIOLATION", "提案必须包含全部段落分支")
    variants = {}
    for segment in plan["segments"]:
        key = segment["id"]
        variant = next((item for item in segment["variants"] if item["id"] == selected[key]), None)
        require(variant and variant["status"] == "APPROVED", "CONSTRAINT_VIOLATION", "选中的稿件未审核")
        variants[key] = variant
    return variants


def verify_plan_change(plan: DOC, state: DOC, selected: dict[str, str]) -> set[str]:
    variants = chosen_variants(plan, selected)
    active = available_segments(plan, state)
    active_ids = {segment["id"] for segment in active}
    for key, old in state["selected_variants"].items():
        require(selected[key] == old or (key not in state["started_segments"] and key in active_ids),
                "CONSTRAINT_VIOLATION", "准备中的提案只能更改未来未开始段落")
    covered = {key for key, item in state["coverage"].items() if item["status"] == "COVERED"}
    claims = {item["id"]: item for item in plan["claims"]}
    for segment in active:
        for block in variants[segment["id"]]["blocks"]:
            key = block["claim_id"]
            if key is None or key in covered:
                continue
            require(set(claims[key]["requires"]) <= covered, "CONSTRAINT_VIOLATION", "后续稿件缺少更早的前置论点")
            covered.add(key)
    require(all(not claim["mandatory"] or key in covered for key, claim in claims.items()),
            "CONSTRAINT_VIOLATION", "仍有无法覆盖的必讲论点")
    return {segment["speaker_id"] for segment in active}


def validate_allocation(plan: DOC, state: DOC, selected: dict[str, str],
                        budgets: dict[str, int], reserve: int) -> None:
    future_members = verify_plan_change(plan, state, selected)
    require(budgets.keys() == state["budget_ms"].keys() and sum(budgets.values()) + reserve == plan["total_ms"],
            "CONSTRAINT_VIOLATION", "团队预算必须守恒，并包含所有成员")
    for member in plan["members"]:
        key = member["id"]
        minimum = member["min_ms"] if key in future_members else 0
        require(budgets[key] >= max(minimum, state["used_ms"][key]), "CONSTRAINT_VIOLATION",
                "成员预算不得低于已用时间或其最低预算")


def build_proposal(state: DOC, plan: DOC, principal: Principal, selected: dict[str, str],
                   budget: dict[str, int], reserve: int, explanation: str, *,
                   kind: str = "MANUAL_BUDGET", remaining: int = 0, savings: int = 0,
                   search_complete: bool = True) -> DOC:
    validate_allocation(plan, state, selected, budget, reserve)
    affected = {key for key, amount in budget.items() if amount != state["budget_ms"][key]}
    affected.update(segment["speaker_id"] for segment in plan["segments"]
                    if selected[segment["id"]] != state["selected_variants"][segment["id"]])
    require(bool(affected), "CONSTRAINT_VIOLATION", "没有需要确认的调整")
    reviewers = [principal.actor_id]
    if len(plan["members"]) > 1:
        reviewers.extend(member_actor(member) for member in sorted(affected))
    return {
        "id": uuid4().hex, "kind": kind, "status": "PENDING", "plan_rev": state["plan_rev"],
        "basis_state_rev": state["state_rev"], "created_ms": state["elapsed_ms"],
        "expires_ms": state["elapsed_ms"] + 15000, "selected_variants": dict(selected),
        "budget_ms": dict(budget), "reserve_ms": reserve, "affected_member_ids": sorted(affected),
        "required_actor_ids": reviewers, "acked_actor_ids": [], "savings_ms": savings,
        "estimated_remaining_ms": remaining, "explanation": explanation, "search_complete": search_complete,
    }


def publish_proposal(transition: Transition, proposal: DOC) -> None:
    previous = transition.state["proposal"]
    if previous and previous["status"] in PENDING:
        transition.emit("proposal.changed", proposal={**previous, "status": "EXPIRED"})
    transition.emit("proposal.changed", proposal=proposal)


def handle_proposal(transition: Transition, plan: DOC, action: str, payload: DOC,
                    principal: Principal, verify_auto) -> None:
    state = transition.state
    if action == "proposal.create":
        require(state["phase"] in {"READY", "RUNNING", "PAUSED"}, "INVALID_STATE", "会话当前不能调整预算")
        proposal = build_proposal(state, plan, principal, payload["selected_variants"], payload["budget_ms"],
                                  payload["reserve_ms"], payload["reason"])
        publish_proposal(transition, proposal)
        return
    proposal = state["proposal"]
    require(proposal and proposal["id"] == payload["proposal_id"], "NOT_FOUND", "提案不存在")
    require(proposal["status"] in PENDING, "INVALID_STATE", "提案已处理")
    if action == "proposal.withdraw":
        transition.emit("proposal.changed", proposal={**proposal, "status": "WITHDRAWN"})
        return
    require(principal.actor_id in proposal["required_actor_ids"], "FORBIDDEN", "此提案不需你确认")
    if action == "proposal.reject":
        transition.emit("proposal.changed", proposal={**proposal, "status": "REJECTED"})
        return
    if principal.actor_id in proposal["acked_actor_ids"]:
        return
    ack = [*proposal["acked_actor_ids"], principal.actor_id]
    confirmed = {**proposal, "acked_actor_ids": ack}
    if set(ack) != set(proposal["required_actor_ids"]):
        transition.emit("proposal.changed", proposal={**confirmed, "status": "PARTIALLY_ACKED"})
        return
    selected, budget, reserve = (proposal[key] for key in ("selected_variants", "budget_ms", "reserve_ms"))
    validate_allocation(plan, state, selected, budget, reserve)
    if proposal["kind"] == "AUTO":
        verify_auto(plan, state, proposal)
    transition.emit("schedule.applied", proposal={**confirmed, "status": "APPLIED"},
                    selected_variants=selected, budget_ms=budget, reserve_ms=reserve)
