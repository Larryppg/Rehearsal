import importlib.util
import json
from pathlib import Path

import pytest

from src.packages.contracts import ContractError


SOURCE = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "rehearsal_compiler", SOURCE / "packages" / "script-compiler" / "rehearsal_compiler.py"
)
compiler = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(compiler)
REVIEWED_AT = "2026-12-07T04:30:00Z"


@pytest.fixture
def frozen_plan():
    path = SOURCE / "tests" / "fixtures" / "session_simulation.json"
    return json.loads(path.read_text(encoding="utf-8"))["plan"]


@pytest.fixture
def plan(frozen_plan):
    return {**frozen_plan, "status": "DRAFT"}


def full_ids(plan):
    return [variant["id"] for segment in plan["segments"] for variant in segment["variants"]
            if variant["kind"] == "full"]


def test_review_and_freeze_are_explicit_and_preserve_older_revision(plan):
    old_variant = plan["segments"][0]["variants"][0]
    draft = compiler.prepare_draft(plan)
    with pytest.raises(ContractError, match="approved full"):
        compiler.freeze_plan(draft)
    assert old_variant["status"] == "APPROVED"
    assert draft["segments"][0]["variants"][0]["reviewed_by"] is None

    reviewed = compiler.review_plan(draft, full_ids(draft), "host-test", REVIEWED_AT)
    frozen = compiler.freeze_plan(reviewed)
    assert draft["status"] == "DRAFT"
    assert reviewed["status"] == "REVIEW"
    assert frozen["status"] == "FROZEN"
    assert frozen["segments"][0]["variants"][0]["reviewed_at"] == REVIEWED_AT
    assert frozen["segments"][0]["variants"][1]["status"] == "DRAFT"
    compiler.validate_plan(frozen)

    with pytest.raises(ContractError, match="frozen"):
        compiler.review_plan(frozen, full_ids(frozen), "host-test", REVIEWED_AT)
    next_draft = {**frozen, "id": "plan2", "revision": 2, "status": "DRAFT"}
    revised = compiler.prepare_draft(next_draft)
    assert revised["revision"] == 2
    assert frozen["revision"] == 1
    assert frozen["segments"][0]["variants"][0]["status"] == "APPROVED"
    assert revised["segments"][0]["variants"][0]["status"] == "DRAFT"


def test_existing_fixture_and_reused_block_id_validate(frozen_plan):
    compiler.validate_plan(frozen_plan)


def test_draft_counts_mixed_units_server_side(plan):
    block = plan["segments"][0]["variants"][0]["blocks"][0]
    block["text"] = "漢字𠀀 ＡＢＣ １２.５０，X2!"
    draft = compiler.prepare_draft(plan)
    assert draft["segments"][0]["variants"][0]["blocks"][0]["units"] == {"zh": 3, "en": 3}
    assert block["units"] == {"zh": 0, "en": 6}


@pytest.mark.parametrize(("mutation", "message"), [
    (lambda plan: plan["members"][0].update(min_ms=160_000), "minimum budget"),
    (lambda plan: plan.update(total_ms=100_000), "target budget"),
    (lambda plan: plan["members"][0].update(id="b"), "member ID"),
    (lambda plan: plan["members"][0].update(aliases=["Ｂ"]), "ambiguous"),
    (lambda plan: plan["segments"][1].update(order=3), "segment order"),
    (lambda plan: plan["segments"][0].update(slide_ids=["missing"]), "unknown slide"),
    (lambda plan: plan["segments"][0].update(speaker_id="missing"), "unknown speaker"),
    (lambda plan: plan["segments"][0].update(claim_ids=["c1", "missing"]), "unknown claim"),
    (lambda plan: plan["handoffs"][0].update(next_segment_id="s3"), "handoff target"),
    (lambda plan: plan["claims"][0].update(requires=["missing"]), "unknown prerequisite"),
    (lambda plan: plan["claims"][0].update(requires=["c3"]), "earlier prerequisite"),
    (lambda plan: plan["claims"][0].update(text="   "), "empty claim"),
    (lambda plan: plan["segments"][0]["variants"][0].update(blocks=[]), "empty full"),
    (lambda plan: plan["segments"][0]["variants"][0]["blocks"].pop(0), "every claim"),
])
def test_invalid_draft_preserves_cross_field_constraints(plan, mutation, message):
    mutation(plan)
    with pytest.raises(ContractError, match=message) as error:
        compiler.prepare_draft(plan)
    assert error.value.code == "CONSTRAINT_VIOLATION"


def test_review_rejects_unknown_variant_and_keeps_audit_on_retry(plan):
    draft = compiler.prepare_draft(plan)
    with pytest.raises(ContractError, match="unknown variant"):
        compiler.review_plan(draft, ["other-revision-variant"], "host", REVIEWED_AT)
    reviewed = compiler.review_plan(draft, ["s1full"], "host", REVIEWED_AT)
    assert compiler.review_plan(reviewed, ["s1full"], "other", "2026-12-07T04:35:00Z") == reviewed


def test_review_refuses_variant_removing_mandatory_claim(plan):
    plan["segments"][0]["variants"][1]["blocks"] = []
    draft = compiler.prepare_draft(plan)
    with pytest.raises(ContractError, match="mandatory claim"):
        compiler.review_plan(draft, ["s1short"], "host", REVIEWED_AT)
    assert draft["segments"][0]["variants"][1]["status"] == "DRAFT"


def test_review_refuses_lost_or_changed_critical_number(plan):
    plan["claims"][0]["critical_tokens"] = ["42"]
    plan["segments"][0]["variants"][0]["blocks"][0]["text"] = "We protect 42 claims."
    plan["segments"][0]["variants"][1]["blocks"][0]["text"] = "We protect 42.5 claims."
    draft = compiler.prepare_draft(plan)
    with pytest.raises(ContractError, match="critical token"):
        compiler.review_plan(draft, ["s1short"], "host", REVIEWED_AT)


def test_review_refuses_reordered_same_segment_prerequisite(plan):
    plan["claims"][1]["requires"] = ["c1"]
    short = plan["segments"][0]["variants"][1]
    short["blocks"].insert(0, plan["segments"][0]["variants"][0]["blocks"][1].copy())
    draft = compiler.prepare_draft(plan)
    with pytest.raises(ContractError, match="earlier prerequisite"):
        compiler.review_plan(draft, ["s1short"], "host", REVIEWED_AT)


def test_invalid_wire_document_uses_schema_error(plan):
    plan["segments"][0]["variants"][0]["blocks"][0]["units"] = {"zh": -1, "en": 5}
    with pytest.raises(ContractError) as error:
        compiler.prepare_draft(plan)
    assert error.value.code == "BAD_SCHEMA"
