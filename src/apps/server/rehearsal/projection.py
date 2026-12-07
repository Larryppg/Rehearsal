"""Server-side allowlists shared by snapshots, control events and public screens."""
from math import ceil

from rehearsal_core import Principal
from rehearsal_eta import HANDOFF_MS, PAUSE_RATIO, block_units, chosen, speech_ms
from src.packages.contracts import DOC

from .proposals import available_segments
from .security import member_actor


def entry_time(state: DOC, plan: DOC, member: str) -> int | None:
    if state["phase"] not in {"RUNNING", "PAUSED"}:
        return None
    estimates = {item["member_id"]: item["pace"] for item in state["estimates"]}
    priors = {person["id"]: person["pace_prior"] for person in plan["members"]}
    covered = {key for key, value in state["coverage"].items() if value["status"] == "COVERED"}
    previous = state["active_speaker"]
    wait = 0
    for segment in available_segments(plan, state):
        key = segment["speaker_id"]
        if previous is not None and key != previous:
            wait += HANDOFF_MS
        if key == member:
            return wait
        previous = key
        units = block_units(chosen(segment, state["selected_variants"]), covered)
        wait += ceil(speech_ms(units, estimates.get(key, priors[key])) * (1 + PAUSE_RATIO))
    return None


def view_for(state: DOC, plan: DOC, actor: Principal) -> DOC:
    if actor.role == "HOST":
        return state
    result = {field: state[field] for field in ("session_id", "phase", "seq", "source", "elapsed_ms")}
    if actor.role in {"DISPLAY", "AUDIENCE"}:
        slide = next((slide for slide in plan["slides"] if slide["id"] == state["slide_id"]), None)
        return {**result, "slide_id": state["slide_id"],
                "public_slide": f"第 {slide['order'] + 1} 页 · {slide['public_title']}" if slide else None,
                "public_caption": None}

    member = actor.member_id
    segments = [segment for segment in plan["segments"] if segment["speaker_id"] == member]
    segment_ids = {segment["id"] for segment in segments}
    claim_ids = {claim for segment in segments for claim in segment["claim_ids"]}
    own = lambda selected: {key: value for key, value in selected.items() if key in segment_ids}
    proposal = state["proposal"]
    card = None
    if proposal and member in proposal["affected_member_ids"]:
        card = {
            "id": proposal["id"], "status": proposal["status"],
            "basis_state_rev": proposal["basis_state_rev"], "expires_ms": proposal["expires_ms"],
            "own_budget_ms": proposal["budget_ms"][member], "own_selected_variants": own(proposal["selected_variants"]),
            "own_ack": member_actor(member) in proposal["acked_actor_ids"],
        }
    return {
        **result, **{key: state[key] for key in ("state_rev", "active_speaker", "identity_state", "track_state")},
        "member_id": member, "cursor": state["cursor"] if state["cursor"] in segment_ids else None,
        "own_segments": segments, "own_selected_variants": own(state["selected_variants"]),
        "own_coverage": {key: {**state["coverage"][key], "reason": ""} for key in claim_ids},
        "budget_ms": state["budget_ms"][member], "used_ms": state["used_ms"][member],
        "entry_eta_ms": entry_time(state, plan, member), "proposal": card,
        "eta": next((item for item in state["estimates"] if item["member_id"] == member), None),
    }
