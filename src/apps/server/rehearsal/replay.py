"""Read-only chronological replay and content-free export."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from rehearsal_core import replay, require

from .api import host, plan_or_404, services

router = APIRouter()


@router.get("/sessions/{room_id}/replay")
async def session_replay(room_id: str, request: Request, format: str = "full"):
    host(request)
    rooms, _ = services(request)
    state = rooms.snapshot(room_id)
    require(state["phase"] in {"ENDED", "ABORTED"}, "INVALID_STATE", "请先结束本次演讲")
    plan = plan_or_404(rooms.repo, state["plan_rev"])
    events = rooms.repo.events(room_id)
    media = rooms.repo.media(room_id)
    redacted = any(event["type"] == "privacy.redacted" for event in events)
    if format == "full":
        return {"plan": plan, "events": events, "media": media, "source": state["source"], "redacted": redacted}
    require(format in {"redacted", "text"}, "BAD_SCHEMA", "未知导出格式")
    final = replay(events)
    mandatory = [claim["id"] for claim in plan["claims"] if claim["mandatory"]]
    delivered = sum(final["coverage"][key]["status"] == "COVERED" for key in mandatory)
    summary = {
        "schema_version": "1.0.0", "source": state["source"], "redacted": True,
        "phase": final["phase"], "elapsed_ms": final["elapsed_ms"], "total_ms": plan["total_ms"],
        "overrun_ms": max(0, final["elapsed_ms"] - plan["total_ms"]),
        "mandatory_total": len(mandatory), "mandatory_covered": delivered,
        "timeline": [{key: event[key] for key in ("seq", "type", "t_session_ms")} for event in events],
    }
    if format == "text":
        lines = [f"Rehearsal · {summary['source']}", f"演讲用时 {summary['elapsed_ms']} ms",
                 f"必讲完成 {delivered}/{len(mandatory)}", ""]
        lines.extend(f"{event['t_session_ms']:>8} ms  {event['type']}" for event in summary["timeline"])
        return PlainTextResponse("\n".join(lines), headers={
            "Content-Disposition": 'attachment; filename="rehearsal-report.txt"',
        })
    return JSONResponse(summary, headers={"Content-Disposition": 'attachment; filename="rehearsal-report.json"'})
