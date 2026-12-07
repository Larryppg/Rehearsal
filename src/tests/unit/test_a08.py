from copy import deepcopy

import pytest

from rehearsal.proposals import verify_plan_change
from src.packages.contracts import ContractError
from test_a10 import fixture


def test_unapproved_and_active_variants_are_never_changed():
    bundle = fixture()
    state, plan = bundle["expected_snapshot"], deepcopy(bundle["plan"])
    selected = state["selected_variants"]
    changed = {**selected, "s2": "s2short"}
    assert verify_plan_change(plan, state, changed)
    state["started_segments"].append("s2")
    with pytest.raises(ContractError):
        verify_plan_change(plan, state, changed)
    state["started_segments"].remove("s2")
    plan["segments"][1]["variants"][1]["status"] = "DRAFT"
    with pytest.raises(ContractError):
        verify_plan_change(plan, state, changed)
