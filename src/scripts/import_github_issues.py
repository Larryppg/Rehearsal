#!/usr/bin/env python3
"""Preview, import and verify the Rehearsal task catalog with GitHub CLI."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
REPO = "Larryppg/Rehearsal"
ID = r"[ABC]\d{2}(?:\.\d+)?"
TASK_HEADING = re.compile(rf"^### \[([ x])\] ({ID}) · (.+?)\s*$", re.MULTILINE)
TASK_TITLE = re.compile(rf"^\[({ID})\](?:\s|$)")
TASK_MARKER = re.compile(rf"^<!-- rehearsal-task: ({ID}) -->$", re.MULTILINE)
REQUIRED = {
    "Task ID", "Owner", "Priority", "Stage", "Status", "Dependencies", "Objective",
    "必读文档", "允许修改的文件", "实现要求", "设计约束", "输入与输出",
    "异常处理", "测试命令", "验收标准", "失败后的备选方案", "交付物", "后续关联任务",
}
STATUS = {"TODO": "todo", "IN_PROGRESS": "in-progress", "BLOCKED": "blocked",
          "REVIEW": "review", "DONE": None}
TYPES = {
    "A01": "integration", "A02": "integration", "A19": "integration",
    "A21": "test", "B01": "test", "B06": "test", "B07": "integration",
    "C06": "test", "C13": "integration",
}
LABEL_GROUPS = {
    "owner": {"A": "7c3aed", "B": "2563eb", "C": "047857"},
    "priority": {"P0": "b91c1c", "P1": "a16207", "P2": "475569"},
    "stage": {f"M{i}": "1d76db" for i in range(7)},
    "status": {"todo": "64748b", "in-progress": "1d76db", "blocked": "b91c1c",
               "review": "7c3aed"},
    "type": {kind: "0f766e" for kind in ("bug", "feature", "test", "docs", "integration")},
}


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    details: str
    fields: dict[str, str]

    @property
    def issue_title(self) -> str:
        return f"[{self.id}] {self.title}"

    @property
    def status(self) -> str:
        return self.fields["Status"]

    @property
    def labels(self) -> list[str]:
        labels = [f"owner:{self.fields['Owner']}", f"priority:{self.fields['Priority']}",
                  f"stage:{self.fields['Stage']}", f"type:{TYPES.get(self.id, 'feature')}"]
        if STATUS[self.status]:
            labels.append(f"status:{STATUS[self.status]}")
        return labels

    def issue_body(self, revision: str) -> str:
        link = f"https://github.com/{REPO}/blob/{revision}/TODO.md"
        details = re.sub(r"^- Status: ", "- 导入时状态: ", self.details,
                         count=1, flags=re.MULTILINE)
        if self.id in {"B01", "B02", "B03", "B04", "B05", "B06", "B07"}:
            details += (f"\n\n[感知模块交接与待验条件]"
                        f"(https://github.com/{REPO}/blob/{revision}/HANDOFF.md)")
        return (f"<!-- rehearsal-task: {self.id} -->\n\n"
                f"规范来源：[TODO.md]({link})。状态以本 Issue 为准，依赖沿用任务 ID。\n\n"
                f"{details}\n")


def read_catalog(path: Path) -> dict[str, Task]:
    source = path.read_text(encoding="utf-8")
    tasks: dict[str, Task] = {}
    for heading in TASK_HEADING.finditer(source):
        tick, task_id, title = heading.groups()
        next_heading = re.search(r"^#{1,3} ", source[heading.end():], re.MULTILINE)
        end = heading.end() + next_heading.start() if next_heading else len(source)
        details = source[heading.end():end].strip()
        pairs = re.findall(r"^- ([^:\n]+): (.+)$", details, re.MULTILINE)
        fields = dict(pairs)
        if task_id in tasks or len(pairs) != len(fields) or REQUIRED - fields.keys():
            raise ValueError(f"{task_id} 重复定义或缺少字段：{sorted(REQUIRED - fields.keys())}")
        if (fields["Task ID"] != task_id or fields["Owner"] != task_id[0]
                or fields["Priority"] not in LABEL_GROUPS["priority"]
                or fields["Stage"] not in LABEL_GROUPS["stage"]
                or fields["Status"] not in STATUS or (tick == "x") != (fields["Status"] == "DONE")):
            raise ValueError(f"{task_id} 的 ID、角色、阶段、优先级或状态不一致")
        tasks[task_id] = Task(task_id, title.strip(), details, fields)
    original_ids = {f"{role}{index:02}" for role, count in (("A", 21), ("B", 9), ("C", 13))
                    for index in range(1, count + 1)}
    if not original_ids <= tasks.keys() or len(tasks) < 56:
        raise ValueError("任务目录不完整，需包含全部 43 个原 ID 和现行细分任务")
    for task in tasks.values():
        if task.fields["Dependencies"] == "NONE":
            continue
        dependencies = {dep.strip() for dep in task.fields["Dependencies"].split(",")}
        if dependencies - tasks.keys() or task.id in dependencies:
            raise ValueError(f"{task.id} 有未知依赖或自依赖：{sorted(dependencies)}")
    return tasks


def gh(path: str, *, method: str = "GET", payload: dict | None = None,
       paginate: bool = False):
    args = ["gh", "api", "--hostname", "github.com", f"repos/{REPO}/{path}", "--method", method]
    if paginate:
        args.extend(["--paginate", "--slurp", "-f", "per_page=100"])
    if payload is not None:
        args.extend(["--input", "-"])
    env = {**os.environ, "GH_PROMPT_DISABLED": "1"}
    result = subprocess.run(args, input=json.dumps(payload) if payload is not None else None,
                            capture_output=True, encoding="utf-8", env=env)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"gh API returned {result.returncode}")
    return json.loads(result.stdout)


def discover(tasks: dict[str, Task]) -> dict[str, dict]:
    found = {}
    pages = gh("issues?state=all&sort=created&direction=asc", paginate=True)
    for issue in (item for page in pages for item in page):
        if "pull_request" in issue:
            continue
        markers = set(TASK_MARKER.findall(issue.get("body") or ""))
        title = TASK_TITLE.match(issue["title"])
        identity = markers | ({title[1]} if title else set())
        if not (identity & tasks.keys()):
            continue
        if len(identity) != 1:
            raise ValueError(f"Issue #{issue['number']} 的标题与任务标记冲突")
        task_id = identity.pop()
        if task_id in found:
            raise ValueError(f"{task_id} 对应多个 Issue：#{found[task_id]['number']}、#{issue['number']}")
        found[task_id] = issue
    return found


def ensure_labels() -> None:
    names = {item["name"].casefold() for page in gh("labels", paginate=True) for item in page}
    for group, colors in LABEL_GROUPS.items():
        for value, color in colors.items():
            name = f"{group}:{value}"
            if name.casefold() not in names:
                gh("labels", method="POST", payload={"name": name, "color": color})


def read_map(path: Path) -> dict[str, int]:
    content = json.loads(path.read_text(encoding="utf-8"))
    numbers = content["issues"]
    if (content["repository"] != REPO or not isinstance(numbers, dict)
            or any(type(number) is not int or number <= 0 for number in numbers.values())
            or len(set(numbers.values())) != len(numbers)):
        raise ValueError("ISSUE_MAP.json 的仓库或编号有误")
    return numbers


def issue_numbers(issues: dict[str, dict]) -> dict[str, int]:
    return {task_id: issue["number"] for task_id, issue in issues.items()}


def check_existing_map(numbers: dict[str, int], found: dict[str, dict]) -> None:
    current = issue_numbers(found)
    for task_id, number in numbers.items():
        if current.get(task_id) != number:
            raise ValueError(f"映射中的 {task_id} → #{number} 与 GitHub 上的任务标记不一致")


def save_map(path: Path, numbers: dict[str, int]) -> None:
    data = {"repository": REPO, "issues": dict(sorted(numbers.items()))}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def import_tasks(tasks: dict[str, Task], path: Path, revision: str) -> None:
    found = discover(tasks)
    check_existing_map(read_map(path), found)
    ensure_labels()
    created = 0
    for task_id, task in tasks.items():
        if task_id in found:
            continue
        issue = gh("issues", method="POST",
                   payload={"title": task.issue_title, "body": task.issue_body(revision),
                            "labels": task.labels})
        found[task_id] = issue
        created += 1
        print(f"创建 {task_id} → #{issue['number']}", flush=True)
        if task.status == "DONE":
            try:
                gh(f"issues/{issue['number']}", method="PATCH",
                   payload={"state": "closed", "state_reason": "completed"})
            except RuntimeError as exc:
                raise RuntimeError(f"#{issue['number']} 已创建，结项失败。"
                                   "A 核对证据后将该 Issue 标记 completed，再重跑导入。") from exc
    confirmed = discover(tasks)
    if issue_numbers(confirmed) != issue_numbers(found):
        raise ValueError("远程 Issue 清单在导入期间变化，请复核后重跑")
    save_map(path, issue_numbers(confirmed))
    print(f"{len(confirmed)} 项已映射，本次新建 {created} 项")


def verify(tasks: dict[str, Task], path: Path) -> None:
    issues = discover(tasks)
    numbers = read_map(path)
    if tasks.keys() != issues.keys() or numbers != issue_numbers(issues):
        raise ValueError(f"远程 Issue 或编号映射不全。缺少远程任务：{sorted(tasks.keys() - issues.keys())}")
    available = {item["name"] for page in gh("labels", paginate=True) for item in page}
    expected = {f"{group}:{value}" for group, colors in LABEL_GROUPS.items() for value in colors}
    if expected - available:
        raise ValueError(f"远程缺少标签：{sorted(expected - available)}")
    problems = []
    for task_id, issue in issues.items():
        task = tasks[task_id]
        labels = {item["name"] for item in issue["labels"]}
        values = {name for name in labels if name.startswith(("owner:", "priority:", "stage:"))}
        if values != set(task.labels[:3]):
            problems.append(f"#{issue['number']} {task_id} 的 Owner、Priority 或 Stage 待核对")
        status = labels & {f"status:{value}" for value in LABEL_GROUPS["status"]}
        if issue["state"] == "open" and len(status) != 1:
            problems.append(f"#{issue['number']} {task_id} 缺少唯一有效的状态标签")
        if issue.get("state_reason") == "completed" and status:
            problems.append(f"#{issue['number']} {task_id} 已完成但仍有活动状态标签")
    if problems:
        raise ValueError("\n".join(problems))
    print(f"远程验证通过：{len(issues)} 项、{len(expected)} 个约定标签、编号映射一致")


def checked_revision(todo: Path) -> str:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(ROOT), *args], encoding="utf-8")
    if git("show", "HEAD:TODO.md") != todo.read_text(encoding="utf-8"):
        raise ValueError("正式导入使用已移交和验收的提交，当前 TODO.md 有未提交内容")
    return git("rev-parse", "HEAD").strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="创建缺少的标签和 Issue 并保存映射")
    mode.add_argument("--verify", action="store_true", help="只读验证远程 Issue、标签和映射")
    mode.add_argument("--preview-dir", type=Path, help="本地输出所有正式任务的 Markdown 草稿")
    args = parser.parse_args()
    todo = ROOT / "TODO.md"
    mapping = ROOT / "docs" / "ISSUE_MAP.json"
    try:
        tasks = read_catalog(todo)
        if args.apply:
            revision = checked_revision(todo)
            # One A operator per repository. This lock also rejects overlapping runs in this checkout.
            lock = mapping.parent / ".issue-import.lock"
            with lock.open("x", encoding="utf-8") as handle:
                handle.write(f"{os.getpid()}\n")
            try:
                import_tasks(tasks, mapping, revision)
                verify(tasks, mapping)
            finally:
                lock.unlink()
        elif args.verify:
            verify(tasks, mapping)
        else:
            if args.preview_dir:
                args.preview_dir.mkdir(parents=True, exist_ok=True)
                for task in tasks.values():
                    (args.preview_dir / f"{task.id}.md").write_text(
                        f"# {task.issue_title}\n\n{task.issue_body('main')}", encoding="utf-8")
            groups = Counter(task.fields["Owner"] for task in tasks.values())
            states = Counter(task.status for task in tasks.values())
            print(f"本地预览 {len(tasks)} 项。角色 {dict(sorted(groups.items()))}，"
                  f"来源状态 {dict(sorted(states.items()))}。")
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, KeyError) as exc:
        print(f"导入器终止：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
