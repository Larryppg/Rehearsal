"""HTTP routes for the plan workspace and room commands."""
import os
import re
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse, JSONResponse

from rehearsal_compiler import freeze_plan, prepare_draft, review_plan
from rehearsal_core import Transition, require
from src.packages.contracts import ERROR_HTTP, SCHEMA, validate

from .http_support import bearer, body, client_ip, fields
from .launch_ticket import LOOPBACK
from .media import stage_removal
from .projection import view_for
from .security import iso

router = APIRouter()


def services(request: Request):
    return request.app.state.rooms, request.app.state.credentials


def host(request: Request):
    return request.app.state.credentials.authenticate(bearer(request), None, host_only=True).actor


def plan_or_404(repo, key: str):
    plan = repo.plan(key)
    require(plan is not None, "NOT_FOUND", "讲稿版本不存在")
    return plan


@router.post("/auth/host")
async def login(request: Request):
    _, credentials = services(request)
    require(os.getenv("APP_ENV") != "production" or request.url.scheme == "https",
            "FORBIDDEN", "正式部署的主持登录需要 HTTPS")
    credentials.limit("host", client_ip(request), 10)
    data = await body(request, "HostAuthRequest")
    token = validate("RoleToken", credentials.login(data["secret"]))
    return {key: token[key] for key in ("token", "expires_at")}


@router.post("/auth/host/startup", include_in_schema=False)
async def startup_login(request: Request):
    _, credentials = services(request)
    launch = credentials.local_launch
    headers = request.headers
    require(
        launch is not None and os.getenv("APP_ENV") != "production"
        and client_ip(request) == LOOPBACK and request.url.scheme == "http"
        and headers.getlist("host") == [launch.authority] and headers.getlist("origin") == [launch.origin]
        and not any(name in {"forwarded", "x-real-ip"} or name.startswith("x-forwarded-") for name in headers),
        "FORBIDDEN", "请在主持电脑上双击 START.bat，或使用主持密钥登录",
    )
    credentials.limit("startup", LOOPBACK)
    data = fields(await body(request), ticket=str)
    token = validate("RoleToken", credentials.redeem_launch(launch, data["ticket"]))
    return {key: token[key] for key in ("token", "expires_at")}


@router.post("/auth/host/logout", status_code=204)
async def logout(request: Request) -> Response:
    _, credentials = services(request)
    credentials.logout_host(bearer(request))
    return Response(status_code=204)


@router.get("/projects")
async def projects(request: Request):
    host(request)
    rooms, _ = services(request)
    return rooms.repo.projects()


@router.post("/projects", status_code=201)
async def create_project(request: Request):
    host(request)
    rooms, _ = services(request)
    data = fields(await body(request), title=str)
    project = validate("Project", {"id": uuid4().hex, "title": data["title"].strip()})
    rooms.repo.insert_project(project)
    return project


@router.get("/projects/{project_id}/plans")
async def list_plans(project_id: str, request: Request):
    host(request)
    rooms, _ = services(request)
    require(rooms.repo.project(project_id) is not None, "NOT_FOUND", "项目不存在")
    return rooms.repo.plans(project_id)


@router.post("/projects/{project_id}/plans", status_code=201)
async def create_plan(project_id: str, request: Request):
    host(request)
    rooms, _ = services(request)
    value = await body(request, "PlanRevision")
    with rooms.lock, rooms.repo.write():
        require(rooms.repo.project(project_id) is not None, "NOT_FOUND", "项目不存在")
        revision = rooms.repo.db.execute(
            "SELECT COALESCE(MAX(revision), 0) + 1 FROM plans WHERE project_id = ?",
            (project_id,),
        ).fetchone()[0]
        plan = prepare_draft({**value, "id": uuid4().hex, "project_id": project_id, "revision": revision})
        rooms.repo.insert_plan(plan)
    return plan


@router.get("/plans/{plan_id}")
async def get_plan(plan_id: str, request: Request):
    host(request)
    rooms, _ = services(request)
    return plan_or_404(rooms.repo, plan_id)


@router.patch("/plans/{plan_id}")
async def patch_plan(plan_id: str, request: Request):
    host(request)
    rooms, _ = services(request)
    value = await body(request, "PlanRevision")
    with rooms.lock, rooms.repo.write():
        stored = plan_or_404(rooms.repo, plan_id)
        require(stored["status"] != "FROZEN", "INVALID_STATE", "冻结版不可编辑，请创建新修订")
        require(value["revision"] == stored["revision"], "REV_CONFLICT", "讲稿修订不匹配")
        plan = prepare_draft({**value, "id": plan_id, "project_id": stored["project_id"]})
        rooms.repo.edit_plan(plan)
    return plan


@router.post("/plans/{plan_id}/review")
async def review(plan_id: str, request: Request):
    actor = host(request)
    rooms, _ = services(request)
    data = fields(await body(request), variant_ids=list)
    with rooms.lock, rooms.repo.write():
        plan = review_plan(plan_or_404(rooms.repo, plan_id), data["variant_ids"], actor.actor_id, iso())
        rooms.repo.edit_plan(plan)
    return plan


@router.post("/plans/{plan_id}/freeze")
async def freeze(plan_id: str, request: Request):
    host(request)
    rooms, _ = services(request)
    data = fields(await body(request), revision=int)
    with rooms.lock, rooms.repo.write():
        stored = plan_or_404(rooms.repo, plan_id)
        require(data["revision"] == stored["revision"], "REV_CONFLICT", "讲稿修订不匹配")
        plan = freeze_plan(stored)
        rooms.repo.edit_plan(plan)
    return plan


@router.get("/sessions")
async def list_rooms(request: Request):
    host(request)
    rooms, _ = services(request)
    return rooms.repo.rooms()


@router.post("/sessions", status_code=201)
async def create_session(request: Request):
    actor = host(request)
    rooms, _ = services(request)
    value = await body(request, "CreateSession")
    plan = plan_or_404(rooms.repo, value["plan_rev"])
    return rooms.create(plan, value, actor)


@router.post("/sessions/quick", status_code=201)
async def quick_rehearsal(request: Request):
    actor = host(request)
    rooms, _ = services(request)
    data = fields(await body(request), script=str, request_id=str)
    script = data["script"]
    limit = SCHEMA["$defs"]["Block"]["properties"]["text"]["maxLength"]
    require(bool(script.strip()), "CONSTRAINT_VIOLATION", "请先粘贴一段讲稿")
    require(len(script) <= limit, "CONSTRAINT_VIOLATION", f"讲稿最多可输入 {limit:,} 个字符")
    try:
        script.encode("utf-8")
    except UnicodeEncodeError:
        require(False, "BAD_SCHEMA", "讲稿包含无效字符")
    require(re.fullmatch(r"[a-f0-9]{32}", data["request_id"]) is not None,
            "BAD_SCHEMA", "试讲请求编号无效")
    return rooms.create_quick(script, data["request_id"], actor)


@router.get("/sessions/{room_id}/snapshot")
async def snapshot(room_id: str, request: Request):
    rooms, credentials = services(request)
    actor = credentials.authenticate(bearer(request), room_id).actor
    state = rooms.snapshot(room_id)
    return view_for(state, plan_or_404(rooms.repo, state["plan_rev"]), actor)


@router.post("/sessions/{room_id}/commands")
async def command(room_id: str, request: Request):
    rooms, credentials = services(request)
    token = bearer(request)
    credentials.authenticate(token, room_id)
    value = await body(request, "Command")
    actor = credentials.authenticate(token, room_id).actor
    require(room_id == value["session_id"], "BAD_SCHEMA", "会话编号不匹配")
    result = rooms.command(value, actor)
    return JSONResponse(result, status_code=ERROR_HTTP[result["code"]])


@router.post("/sessions/{room_id}/invites", status_code=201)
async def invite(room_id: str, request: Request):
    host(request)
    value = await body(request, "InviteRequest")
    rooms, credentials = services(request)
    state = rooms.snapshot(room_id)
    role, member = value["role"], value["member_id"]
    require(role != "HOST", "FORBIDDEN", "邀请码不能授予主持权限")
    require(member in state["budget_ms"] if role == "MEMBER" else member is None,
            "CONSTRAINT_VIOLATION", "邀请码需要与角色匹配的成员")
    return credentials.invite(room_id, role, member)


@router.post("/sessions/{room_id}/join")
async def join(room_id: str, request: Request):
    rooms, credentials = services(request)
    credentials.limit("join", client_ip(request))
    data = await body(request, "JoinRequest")
    return validate("RoleToken", credentials.join(room_id, data["code"]))


@router.delete("/sessions/{room_id}/tokens/{actor_id}")
async def revoke(room_id: str, actor_id: str, request: Request):
    host(request)
    rooms, credentials = services(request)
    rooms.snapshot(room_id)
    validate("Id", actor_id)
    credentials.revoke(room_id, actor_id)
    return {"revoked": True}


@router.delete("/sessions/{room_id}/media")
async def delete_media(room_id: str, request: Request):
    actor = host(request)
    data = fields(await body(request), confirmed=bool)
    require(data["confirmed"], "CONSTRAINT_VIOLATION", "删除录音需要显式确认")
    rooms, _ = services(request)
    audio = request.app.state.audio
    with rooms.lock:
        at = rooms.now()
        state = rooms.snapshot(room_id, at)
        require(room_id not in audio.leases, "INVALID_STATE", "请先停止采音")
        media_ids = [item["id"] for item in rooms.repo.media(room_id)]
        change = Transition(state, actor.actor_id)
        change.emit("privacy.redacted", reason="主持确认删除原始媒体", media_ids=media_ids)
        with stage_removal(audio.media_root, room_id), rooms.repo.write():
            rooms.repo.db.execute("DELETE FROM media WHERE session_id = ?", (room_id,))
            rooms.repo.write_room(change.state, change.events)
        rooms.publish_committed(change, at)
    return {"deleted": media_ids}


@router.get("/sessions/{room_id}/media/{media_id}")
async def get_media(room_id: str, media_id: str, request: Request):
    host(request)
    rooms, _ = services(request)
    rooms.snapshot(room_id)
    item = next((item for item in rooms.repo.media(room_id) if item["id"] == media_id), None)
    require(item and item["available"], "NOT_FOUND", "录音不可用")
    path = request.app.state.audio.media_root / room_id / (item["id"] + ".wav")
    require(path.is_file(), "NOT_FOUND", "录音不可用")
    return FileResponse(path, media_type="audio/wav")
