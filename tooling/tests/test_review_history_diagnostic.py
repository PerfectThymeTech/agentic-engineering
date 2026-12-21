"""Offline tests for the read-only review-history diagnostic (specs/254-review-history-diagnostic)."""
import contextlib
import importlib.util
import io
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tooling/tests/fixtures/review_history_diagnostic"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


triage_sweep = load("triage_sweep", ROOT / "tooling/ci/triage_sweep.py")


def control():
    return json.loads((FIXTURES / "control.json").read_text(encoding="utf-8"))


def control_gh(data, calls):
    """Serve the control the way `gh` would, for the unchanged reader."""
    repo, pr = data["repository"], data["pr"]

    def gh_text(args, **kwargs):
        calls.append(args)
        if args == ["api", "--paginate", "--slurp", f"repos/{repo}/issues/{pr}/timeline?per_page=100"]:
            return json.dumps(data["rest_timeline_pages"])
        if args == ["api", f"repos/{repo}/pulls/{pr}", "--jq", ".head.sha"]:
            return data["head"] + "\n"
        prefix = f"repos/{repo}/collaborators/"
        if len(args) == 2 and args[1].startswith(prefix) and args[1].endswith("/permission"):
            return json.dumps(data["collaborator_permissions"][args[1][len(prefix):-len("/permission")]])
        assert args[:2] == ["api", "graphql"], args
        fields = dict(arg.split("=", 1) for arg in args if "=" in arg)
        if "IssueComment" in fields["query"]:
            return json.dumps({"data": {"node": data["issue_comment_nodes"][fields["id"]]}})
        pull = {"headRefOid": data["head"]}
        if "reviewThreads" in fields["query"]:
            pull["reviewThreads"] = {"nodes": data["review_threads"],
                                     "pageInfo": {"hasNextPage": False, "endCursor": "R1"}}
        if "timelineItems" in fields["query"]:
            pages = data["graphql_label_pages"]
            index = 0 if "after" not in fields else 1 + [p["pageInfo"]["endCursor"] for p in pages].index(fields["after"])
            pull["timelineItems"] = pages[index]
        return json.dumps({"data": {"repository": {"pullRequest": pull}}})
    return gh_text


class ControlFixtureTest(unittest.TestCase):
    """T001: the synthetic control holds 19 starts and 7 boundaries in both views for the unchanged reader."""

    def test_control_has_nineteen_starts_and_seven_boundaries_in_both_views(self):
        data = control()
        repo, lock = data["repository"], data["lock_label"]
        calls = []
        env = {"BLOCKED_USERS": "", "GITHUB_SERVER_URL": "https://github.com", "HARNESS_SHA": ""}
        with patch.object(triage_sweep, "gh_text", side_effect=control_gh(data, calls)), \
                patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()) as out:
            decides = triage_sweep.decision_checker(repo)
            timeline, threads = triage_sweep.verified_review_history(repo, data["pr"], decides, head=data["head"])
            rest = triage_sweep._label_locks((e for e in timeline if e["event"] == "labeled"), "created_at")
            nodes = [node for page in data["graphql_label_pages"] for node in page["nodes"]]
            graphql = triage_sweep._label_locks(iter(json.loads(json.dumps(nodes))), "createdAt")
            boundaries = {view: triage_sweep.decisive_boundaries(threads, decides, locks)
                          for view, locks in (("rest", rest), ("graphql", graphql))}

        self.assertEqual((len(rest), len(graphql)), (data["expected"]["starts"],) * 2)
        self.assertEqual(sum(e["event"] == "labeled" and e["label"]["name"] == lock for e in timeline), 19)
        self.assertEqual(sum(n["label"]["name"] == lock for n in nodes), 19)
        self.assertEqual(boundaries["rest"], boundaries["graphql"])
        self.assertEqual(len(boundaries["rest"]), data["expected"]["boundaries"])
        # Both views give every boundary the same round start, so the reader read both and completed.
        report = json.loads(out.getvalue().split("Review history: ", 1)[1])
        self.assertEqual(report["coverage"], "complete")
        self.assertEqual(report["labels"]["locks"], 19)
        self.assertEqual(report["timeline"]["locks"], 19)
        self.assertEqual(report["labels"]["pages"], len(data["graphql_label_pages"]))
        self.assertEqual(report["timeline"]["pages"], len(data["rest_timeline_pages"]))
        # The grouped-decision completion is read through the auxiliary reads (Q54) and retires its thread.
        grouped = next(t for t in threads if t["id"] == "PRRT_T08")
        self.assertIn("grouped_completed", grouped)
        self.assertTrue(any("IssueComment" in arg for args in calls for arg in args))
        self.assertTrue(any(args[1].endswith("/permission") for args in calls if len(args) == 2))

    def test_control_uses_synthetic_identities_only(self):
        text = (FIXTURES / "control.json").read_text(encoding="utf-8")
        data = json.loads(text)
        self.assertEqual(data["repository"], "octo/repo")
        self.assertNotIn("PerfectThymeTech", text)
        self.assertNotIn("marvinbuss", text)

    def test_accepted_permissions_table_lists_each_rest_endpoint_once(self):
        table = json.loads((FIXTURES / "accepted_permissions.json").read_text(encoding="utf-8"))
        paths = [entry["path"] for entry in table["endpoints"]]
        self.assertEqual(len(paths), len(set(paths)))
        accepted = {entry["path"]: entry["accepted"] for entry in table["endpoints"]}
        self.assertEqual(accepted["/repos/{owner}/{repo}/collaborators/{username}/permission"], "metadata=read")
        for value in accepted.values():
            for permission_set in value.split(";"):
                for pair in permission_set.split(","):
                    name, level = pair.strip().split("=")
                    self.assertRegex(name, r"^[a-z_]+$")
                    self.assertEqual(level, "read")


if __name__ == "__main__":
    unittest.main()
