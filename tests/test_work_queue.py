"""Unit tests for core.work_queue locking, area inference, and GitHub API workflows."""

from __future__ import annotations

from pathlib import Path
import unittest

from core.config import load_devkit_config
from core.work_queue import (
    WorkQueueError,
    claim_issue,
    complete_issue,
    detect_active_conflicts,
    extract_issue_target_files,
    infer_area_labels_from_paths,
    list_queue,
    probe_host_resources,
    targets_overlap,
)

DEVKIT_ROOT = Path(__file__).resolve().parent.parent


class TestWorkQueue(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_cfg = load_devkit_config(
            DEVKIT_ROOT,
            config_path=DEVKIT_ROOT / "examples" / "single-package" / "devkit.json",
        )

    def test_area_inference_and_seam_exclusion(self) -> None:
        areas = infer_area_labels_from_paths(
            ["src/router.py", "src/object_store.py", "pyproject.toml"],
            self.sample_cfg,
        )
        self.assertEqual(areas, ["area:routing", "area:storage"])

    def test_target_file_extraction_and_overlap_locking(self) -> None:
        body = "Fix bug\n\n## Target Files\n- `src/router.py`\n- `tests/test_router.py`\n"
        self.assertEqual(extract_issue_target_files(body), ["src/router.py", "tests/test_router.py"])
        self.assertTrue(targets_overlap("src/**", "src/router.py"))
        self.assertFalse(targets_overlap("src/a.py", "src/b.py"))

        active_issue = {
            "number": 10,
            "labels": [{"name": "in-progress:local"}, {"name": "area:routing"}],
            "body": "## Target Files\n- `src/router.py`\n",
        }
        disjoint = {
            "number": 11,
            "labels": [{"name": "greenlit:cloud"}, {"name": "area:routing"}],
            "body": "## Target Files\n- `src/dispatcher.py`\n",
        }
        overlapping = {
            "number": 12,
            "labels": [{"name": "greenlit:cloud"}, {"name": "area:routing"}],
            "body": "## Target Files\n- `src/router.py`\n",
        }
        no_targets = {
            "number": 13,
            "labels": [{"name": "greenlit:cloud"}, {"name": "area:routing"}],
            "body": "No target files declared",
        }
        self.assertEqual(detect_active_conflicts(disjoint, [active_issue], self.sample_cfg), [])
        self.assertEqual(detect_active_conflicts(overlapping, [active_issue], self.sample_cfg)[0]["reason"], "target_file_overlap")
        self.assertEqual(detect_active_conflicts(no_targets, [active_issue], self.sample_cfg)[0]["reason"], "area_lock_no_target_files")

    def test_claim_and_cloud_draft_fail_closed(self) -> None:
        issues_db = {
            1: {"number": 1, "title": "Blocked", "labels": [{"name": "blocked"}, {"name": "greenlit:cloud"}], "body": ""},
            2: {"number": 2, "title": "DraftOnly", "labels": [{"name": "greenlit:cloud-draft"}], "body": ""},
            3: {"number": 3, "title": "Ready", "labels": [{"name": "greenlit:cloud"}, {"name": "area:routing"}], "body": "## Target Files\n- `src/router.py`\n"},
        }
        patched = []

        def fake_req(method, url, payload, token):
            if method == "GET" and url.endswith("/issues/1"):
                return issues_db[1]
            if method == "GET" and url.endswith("/issues/2"):
                return issues_db[2]
            if method == "GET" and url.endswith("/issues/3"):
                return issues_db[3]
            if method == "GET" and "/issues?state=open" in url:
                return list(issues_db.values())
            if method in ("PATCH", "POST"):
                patched.append((method, url, payload))
                return {"number": 99, "html_url": "https://github.com/acme/sample-service/pull/99"}
            return {}

        with self.assertRaises(WorkQueueError):
            claim_issue("acme/sample-service", self.sample_cfg, "tok", issue_number=1, branch="b1", requester=fake_req)
        with self.assertRaises(WorkQueueError):
            complete_issue("acme/sample-service", self.sample_cfg, "tok", issue_number=2, branch="b2", summary="s", env="cloud", requester=fake_req)

        q = list_queue("acme/sample-service", self.sample_cfg, "tok", requester=fake_req)
        self.assertEqual([x["number"] for x in q["claimable_now"]], [2, 3])

        res = claim_issue("acme/sample-service", self.sample_cfg, "tok", issue_number=3, branch="cloud/issue-3", requester=fake_req)
        self.assertEqual(res["claimed_label"], "in-progress:cloud")
        self.assertTrue(any(m == "PATCH" and "/issues/3" in u for m, u, _ in patched))

    def test_probe_host_resources_returns_valid_shape(self) -> None:
        info = probe_host_resources()
        self.assertIn(info["status"], ("ok", "unavailable"))
        self.assertIsInstance(info["max_safe_workers"], int)


if __name__ == "__main__":
    unittest.main()
