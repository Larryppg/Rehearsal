"""Scoped bearer credentials, one-time invitations and origin policy."""
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import os
import secrets
from threading import Lock
from time import monotonic, time

from rehearsal_core import Principal, require
from src.packages.contracts import DOC

from .launch_ticket import LocalLaunch
from .storage import Repository


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def member_actor(member_id: str) -> str:
    return f"m-{digest(member_id)[:32]}"


def iso(timestamp: int | None = None) -> str:
    return datetime.fromtimestamp(time() if timestamp is None else timestamp, timezone.utc).isoformat()


def origin_allowed(headers, scheme: str) -> bool:
    origin = headers.get("origin")
    if origin is None:
        return True
    explicit = {value.strip().rstrip("/") for value in os.getenv("PUBLIC_ORIGIN", "").split(",")}
    scheme = "https" if scheme in {"https", "wss"} else "http"
    return origin in explicit or origin == f"{scheme}://{headers.get('host')}"


@dataclass(frozen=True)
class Grant:
    actor: Principal
    room: str | None


class Credentials:
    def __init__(self, repo: Repository, local_launch: LocalLaunch | None = None):
        self.repo = repo
        self.local_launch = local_launch
        self.launch_lock = Lock()
        self.used_launch_nonces: dict[str, int] = {}
        self.attempts: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        repo.db.executescript("""
            CREATE TABLE IF NOT EXISTS tokens (
                digest TEXT PRIMARY KEY, role TEXT NOT NULL, actor_id TEXT NOT NULL,
                member_id TEXT, room TEXT REFERENCES sessions(id), expires INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS invitations (
                digest TEXT PRIMARY KEY, role TEXT NOT NULL, member_id TEXT,
                room TEXT NOT NULL REFERENCES sessions(id), expires INTEGER NOT NULL
            );
        """)

    def limit(self, operation: str, ip: str, maximum: int = 20) -> None:
        now = time()
        if len(self.attempts) >= 1024:
            self.attempts = defaultdict(deque, {
                key: queue for key, queue in self.attempts.items() if queue and now - queue[-1] < 60
            })
        require(len(self.attempts) < 1024 or (operation, ip) in self.attempts,
                "RATE_LIMIT", "请求过多，请稍后重试")
        seen = self.attempts[(operation, ip)]
        while seen and now - seen[0] >= 60:
            seen.popleft()
        require(len(seen) < maximum, "RATE_LIMIT", "请求过多，请稍后重试")
        seen.append(now)

    def login(self, submitted: str) -> DOC:
        configured = os.getenv("HOST_SECRET", "")
        require(len(configured.encode()) >= 32, "PROVIDER_UNAVAILABLE",
                "请先在主机配置至少 32 字节的 HOST_SECRET")
        require(hmac.compare_digest(digest(submitted), digest(configured)),
                "UNAUTHENTICATED", "主持凭据无效")
        return self.issue(Principal("host", "HOST"), None)

    def redeem_launch(self, launch: LocalLaunch, ticket: str) -> DOC:
        with self.launch_lock:
            now = int(monotonic())
            proof = launch.verify(os.getenv("HOST_SECRET", ""), ticket, now)
            require(proof is not None, "UNAUTHENTICATED", "启动链接已失效，请双击 START.bat")
            nonce, expires = proof
            self.used_launch_nonces = {key: expiry for key, expiry in self.used_launch_nonces.items()
                                      if expiry > now}
            require(nonce not in self.used_launch_nonces, "UNAUTHENTICATED", "启动链接已使用，请双击 START.bat")
            token = self.issue(Principal("host", "HOST"), None)
            self.used_launch_nonces[nonce] = expires
            return token

    def logout_host(self, token: str | None) -> None:
        self.authenticate(token, None, host_only=True)
        assert token is not None
        self.repo.db.execute("DELETE FROM tokens WHERE digest = ?", (digest(token),))

    def issue(self, actor: Principal, room: str | None) -> DOC:
        token = secrets.token_urlsafe(32)
        expires = int(time()) + 8 * 3600
        self.repo.db.execute("INSERT INTO tokens VALUES (?, ?, ?, ?, ?, ?)", (
            digest(token), actor.role, actor.actor_id, actor.member_id, room, expires,
        ))
        return {"token": token, "role": actor.role, "actor_id": actor.actor_id,
                "expires_at": iso(expires)}

    def authenticate(self, token: str | None, room: str | None, *, host_only: bool = False) -> Grant:
        require(bool(token) and len(token) <= 512, "UNAUTHENTICATED", "请先连接会话")
        row = self.repo.db.execute(
            "SELECT role, actor_id, member_id, room FROM tokens WHERE digest = ? AND expires > ?",
            (digest(token), int(time())),
        ).fetchone()
        require(row is not None, "UNAUTHENTICATED", "凭据已过期或无效")
        role, actor, member, scope = row
        require((scope is None or scope == room) and (not host_only or role == "HOST"),
                "FORBIDDEN", "无权访问该资源")
        return Grant(Principal(actor, role, member), scope)

    def invite(self, room: str, role: str, member: str | None) -> DOC:
        code = secrets.token_urlsafe(16)
        expires = int(time()) + 900
        self.repo.db.execute("INSERT INTO invitations VALUES (?, ?, ?, ?, ?)",
                             (digest(code), role, member, room, expires))
        return {"code": code, "expires_at": iso(expires)}

    def join(self, room: str, code: str) -> DOC:
        with self.repo.write():
            row = self.repo.db.execute(
                "DELETE FROM invitations WHERE digest = ? AND room = ? AND expires > ? "
                "RETURNING role, member_id",
                (digest(code), room, int(time())),
            ).fetchone()
            require(row is not None, "UNAUTHENTICATED", "邀请码无效、已用或已过期")
            role, member = row
            actor_id = member_actor(member) if member else f"{role.lower()}-{secrets.token_hex(10)}"
            return self.issue(Principal(actor_id, role, member), room)

    def revoke(self, room: str, actor_id: str) -> None:
        self.repo.db.execute("DELETE FROM tokens WHERE room = ? AND actor_id = ?", (room, actor_id))
