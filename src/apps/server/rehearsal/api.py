"""HTTP routes for the plan workspace and room commands."""
import os
from uuid import uuid4

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from rehearsal_compiler import freeze_plan, prepare_draft, review_plan
from rehearsal_core import require
from src.packages.contracts import ERROR_HTTP, validate

from .http_support import bearer, body, client_ip, fields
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
    return validate("RoleToken", credentials.login(data["secret"]))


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


@router.get("/sessions/{room_id}/snapshot")
async def snapshot(room_id: str, request: Request):
    host(request)
    rooms, _ = services(request)
    return rooms.snapshot(room_id)


@router.post("/sessions/{room_id}/commands")
async def command(room_id: str, request: Request):
    actor = host(request)
    rooms, _ = services(request)
    value = await body(request, "Command")
    require(room_id == value["session_id"], "BAD_SCHEMA", "会话编号不匹配")
    result = rooms.command(value, actor)
    return JSONResponse(result, status_code=ERROR_HTTP[result["code"]])
