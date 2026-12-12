"""Exercise import retries and conflict checks without touching GitHub."""

from pathlib import Path

import pytest

from src.scripts import import_github_issues as importer


CATALOG = Path(__file__).resolve().parents[3] / "TODO.md"


class FakeGitHub:
    def __init__(self):
        self.issues = []
        self.labels = []
        self.lose_creation_response = False

    def __call__(self, path, *, method="GET", payload=None, paginate=False):
        if path == "labels" and method == "GET":
            assert paginate
            return [self.labels]
        if path == "labels":
            assert method == "POST"
            self.labels.append(payload)
            return payload
        if path == "issues?state=all&sort=created&direction=asc":
            assert method == "GET" and paginate
            return [self.issues[:30], self.issues[30:]]
        if path == "issues":
            assert method == "POST"
            issue = {
                **payload, "number": len(self.issues) + 1, "state": "open",
                "labels": [{"name": label} for label in payload["labels"]],
            }
            self.issues.append(issue)
            if self.lose_creation_response:
                self.lose_creation_response = False
                raise RuntimeError("connection lost after create")
            return issue
        if path.startswith("issues/"):
            assert method == "PATCH"
            self.issues[int(path.split("/")[1]) - 1].update(payload)
            return {}
        raise AssertionError(path)


def setup_import(tmp_path, monkeypatch):
    fake_gh = FakeGitHub()
    monkeypatch.setattr(importer, "gh", fake_gh)
    mapping = tmp_path / "ISSUE_MAP.json"
    importer.save_map(mapping, {})
    return importer.read_catalog(CATALOG), mapping, fake_gh


def test_import_reuses_closed_issues_and_preserves_remote_edits(tmp_path, monkeypatch):
    tasks, mapping, fake_gh = setup_import(tmp_path, monkeypatch)
    importer.import_tasks(tasks, mapping, "main")
    original_map = importer.read_map(mapping)
    assert len(original_map) == len(tasks)
    assert "C10.1" in original_map
    assert fake_gh.issues[0]["state_reason"] == "completed"

    existing = fake_gh.issues[original_map["C03"] - 1]
    existing["body"] += "\nOwner added handoff evidence."
    existing["labels"] = [
        {"name": "status:in-progress" if label["name"] == "status:todo" else label["name"]}
        for label in existing["labels"]
    ]
    existing["assignees"] = [{"login": "teammate"}]
    before = existing.copy()
    importer.import_tasks(tasks, mapping, "main")
    importer.verify(tasks, mapping)
    assert len(fake_gh.issues) == len(tasks)
    assert importer.read_map(mapping) == original_map
    assert existing == before


def test_retry_after_ambiguous_creation_keeps_single_issue(tmp_path, monkeypatch):
    tasks, mapping, fake_gh = setup_import(tmp_path, monkeypatch)
    fake_gh.lose_creation_response = True
    with pytest.raises(RuntimeError, match="connection lost"):
        importer.import_tasks(tasks, mapping, "main")
    assert len(fake_gh.issues) == 1
    importer.import_tasks(tasks, mapping, "main")
    assert len(fake_gh.issues) == len(tasks)
    assert importer.read_map(mapping)["A01"] == 1
    with pytest.raises(ValueError, match="缺少唯一有效"):
        importer.verify(tasks, mapping)
    fake_gh("issues/1", method="PATCH", payload={"state": "closed", "state_reason": "completed"})
    importer.verify(tasks, mapping)


def test_duplicate_ids_prevent_any_writes(tmp_path, monkeypatch):
    tasks, mapping, fake_gh = setup_import(tmp_path, monkeypatch)
    fake_gh.issues = [
        {"title": "[B03] action", "body": "", "number": 1},
        {"title": "Renamed issue", "body": "<!-- rehearsal-task: B03 -->", "number": 2},
    ]
    with pytest.raises(ValueError, match="多个 Issue"):
        importer.import_tasks(tasks, mapping, "main")
    assert not fake_gh.labels
    assert not importer.read_map(mapping)
