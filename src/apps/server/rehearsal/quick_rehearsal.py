"""Prepare an unchanged script as an approved solo rehearsal."""
from uuid import uuid4

from rehearsal_compiler import count_units, freeze_plan, prepare_draft, review_plan
from rehearsal_core import Principal
from src.packages.contracts import DOC, validate

from .security import iso

QUICK_BUDGET_MS = 300_000


def prepare_quick_rehearsal(script: str, actor: Principal) -> tuple[DOC, DOC]:
    project = validate("Project", {"id": uuid4().hex, "title": "快速试讲"})
    units = count_units(script)
    languages = [language for language, count in units.items() if count]
    language = "mixed" if len(languages) > 1 else next(iter(languages), "unknown")
    variant = {
        "id": "full", "kind": "full", "status": "DRAFT", "reviewed_by": None,
        "reviewed_at": None, "transition": "",
        "blocks": [{"id": "script", "text": script, "units": units, "claim_id": None}],
    }
    draft = prepare_draft({
        "id": uuid4().hex, "project_id": project["id"], "revision": 1,
        "language": language, "total_ms": QUICK_BUDGET_MS, "status": "DRAFT",
        "members": [{
            "id": "speaker", "display_name": "试讲者", "aliases": [],
            "target_ms": QUICK_BUDGET_MS, "min_ms": 0,
            "pace_prior": {"zh": 220, "en": 130},
            "comfortable_max": {"zh": 253, "en": 149.5},
        }],
        "segments": [{
            "id": "opening", "order": 0, "speaker_id": "speaker",
            "slide_ids": [], "claim_ids": [], "variants": [variant],
        }],
        "slides": [], "claims": [], "handoffs": [],
    })
    reviewed = review_plan(draft, [variant["id"]], actor.actor_id, iso())
    return project, freeze_plan(reviewed)
