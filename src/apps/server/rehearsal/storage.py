"""Single-instance SQLite persistence for plans, rooms and append-only events."""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3

from src.packages.contracts import DOC

MIGRATION_1 = """
    CREATE TABLE projects (id TEXT PRIMARY KEY, document TEXT NOT NULL);
    CREATE TABLE plans (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
        revision INTEGER NOT NULL, status TEXT NOT NULL, document TEXT NOT NULL,
        UNIQUE (project_id, revision)
    );
    CREATE TABLE sessions (
        id TEXT PRIMARY KEY, plan_rev TEXT NOT NULL REFERENCES plans(id),
        phase TEXT NOT NULL, seq INTEGER NOT NULL, document TEXT NOT NULL
    );
    CREATE TABLE events (
        session_id TEXT NOT NULL REFERENCES sessions(id),
        seq INTEGER NOT NULL, event_id TEXT NOT NULL UNIQUE, document TEXT NOT NULL,
        PRIMARY KEY (session_id, seq)
    );
    CREATE TABLE commands (
        session_id TEXT NOT NULL REFERENCES sessions(id),
        command_id TEXT NOT NULL, request TEXT NOT NULL, result TEXT NOT NULL,
        PRIMARY KEY (session_id, command_id)
    );
    CREATE TABLE media (
        session_id TEXT NOT NULL REFERENCES sessions(id),
        id TEXT NOT NULL, document TEXT NOT NULL,
        PRIMARY KEY (session_id, id)
    );
    PRAGMA user_version = 1;
"""


def encode(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class Repository:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA journal_mode = WAL")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            self.db.executescript("BEGIN IMMEDIATE;\n" + MIGRATION_1 + "\nCOMMIT;")
        elif version != 1:
            self.db.close()
            raise RuntimeError(f"Unsupported database version {version}")

    @contextmanager
    def write(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def close(self) -> None:
        self.db.close()

    def _document(self, sql: str, args: tuple) -> DOC | None:
        row = self.db.execute(sql, args).fetchone()
        return json.loads(row[0]) if row else None

    def project(self, key: str) -> DOC | None:
        return self._document("SELECT document FROM projects WHERE id = ?", (key,))

    def projects(self) -> list[DOC]:
        return [json.loads(row[0]) for row in self.db.execute("SELECT document FROM projects ORDER BY rowid DESC")]

    def insert_project(self, project: DOC) -> None:
        self.db.execute("INSERT INTO projects VALUES (?, ?)", (project["id"], encode(project)))

    def plan(self, key: str) -> DOC | None:
        return self._document("SELECT document FROM plans WHERE id = ?", (key,))

    def plans(self, project_id: str) -> list[DOC]:
        return [json.loads(row[0]) for row in self.db.execute(
            "SELECT document FROM plans WHERE project_id = ? ORDER BY revision DESC", (project_id,),
        )]

    def insert_plan(self, plan: DOC) -> None:
        self.db.execute("INSERT INTO plans VALUES (?, ?, ?, ?, ?)",
                        (plan["id"], plan["project_id"], plan["revision"], plan["status"], encode(plan)))

    def edit_plan(self, plan: DOC) -> bool:
        changed = self.db.execute(
            "UPDATE plans SET status = ?, document = ? WHERE id = ? AND status != 'FROZEN'",
            (plan["status"], encode(plan), plan["id"]),
        )
        return changed.rowcount == 1

    def snapshot(self, key: str) -> DOC | None:
        return self._document("SELECT document FROM sessions WHERE id = ?", (key,))

    def running(self) -> list[DOC]:
        return [json.loads(row[0]) for row in self.db.execute(
            "SELECT document FROM sessions WHERE phase = 'RUNNING'",
        )]

    def rooms(self) -> list[DOC]:
        return [json.loads(row[0]) for row in self.db.execute(
            "SELECT document FROM sessions ORDER BY rowid DESC LIMIT 100",
        )]

    def write_room(self, state: DOC, events: list[DOC], *, new: bool = False) -> None:
        fields = (state["phase"], state["seq"], encode(state))
        if new:
            self.db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?, ?)",
                            (state["session_id"], state["plan_rev"], *fields))
        else:
            self.db.execute("UPDATE sessions SET phase = ?, seq = ?, document = ? WHERE id = ?",
                            (*fields, state["session_id"]))
        self.db.executemany("INSERT INTO events VALUES (?, ?, ?, ?)", (
            (event["session_id"], event["seq"], event["event_id"], encode(event)) for event in events
        ))

    def events(self, room: str, after: int = 0) -> list[DOC]:
        return [json.loads(row[0]) for row in self.db.execute(
            "SELECT document FROM events WHERE session_id = ? AND seq > ? ORDER BY seq", (room, after),
        )]

    def previous_command(self, room: str, command_id: str) -> tuple[str, DOC] | None:
        row = self.db.execute(
            "SELECT request, result FROM commands WHERE session_id = ? AND command_id = ?",
            (room, command_id),
        ).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def add_command(self, command: DOC, result: DOC) -> None:
        self.db.execute("INSERT INTO commands VALUES (?, ?, ?, ?)", (
            command["session_id"], command["command_id"], encode(command), encode(result),
        ))

    def media(self, room: str) -> list[DOC]:
        return [json.loads(row[0]) for row in self.db.execute(
            "SELECT document FROM media WHERE session_id = ? ORDER BY rowid", (room,),
        )]
