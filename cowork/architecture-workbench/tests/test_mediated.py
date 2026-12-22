"""Connector-mediated checks never authenticate a local file as a cloud save."""

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from unittest.mock import patch

from support import TOOLS, ProjectCase, deliver_review, disposition_card, load_tool, review_and_pack, wb


class MediatedChecks(ProjectCase):
    def compare(self, source, download):
        return self.cli("mediated", "compare", "--source", str(source), "--download", str(download))

    def test_no_connector_evidence_stops_before_record_access(self):
        before = wb.package_files(self.root)
        code, result = self.cli("mediated", "check")
        self.assertEqual(code, wb.EXIT_FAIL)
        self.assertEqual(result["status"], "unsupported")
        self.assertFalse(result["cloudVerified"])
        for gap in ("version-bound read-back", "conditional replacement", "independent review",
                    "durable recovery", "exclusive ownership"):
            self.assertIn(gap, result["missing"])
        self.assertIn("Stop", result["next"])
        self.assertEqual(before, wb.package_files(self.root))
        with self.assertRaises(SystemExit):
            self.cli("mediated", "check", "--verified")

    def test_separate_matching_download_proves_bytes_only(self):
        source, download = self.tmp / "source", self.tmp / "download"
        for data in (b"# Example\r\n", b"\x89PNG\x00\xff" * 200000):
            with self.subTest(size=len(data)):
                source.write_bytes(data)
                download.write_bytes(data)
                code, result = self.compare(source, download)
                self.assertEqual(code, wb.EXIT_OK)
                self.assertEqual(result["status"], "bytes-match")
                self.assertEqual(result["bytes"], len(data))
                self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
                self.assertFalse(result["cloudVerified"])
                self.assertNotIn(str(self.tmp), str(result))

    def test_changed_or_truncated_bytes_fail_without_modifying_inputs(self):
        source, download = self.tmp / "source", self.tmp / "download"
        data = b"x" * 1048576 + b"\n"
        source.write_bytes(data)
        for changed in (data[:-1], data[:-1] + b"!", data + b"\x00"):
            download.write_bytes(changed)
            code, result = self.compare(source, download)
            self.assertEqual(code, wb.EXIT_FAIL)
            self.assertIn("differ", result["error"])
            self.assertEqual(download.read_bytes(), changed)
            self.assertEqual(source.read_bytes(), data)

    def test_absent_nonfile_and_same_file_are_not_downloads(self):
        source, alias = self.tmp / "private-name", self.tmp / "alias"
        source.write_bytes(b"sample")
        os.link(source, alias)
        for path in (self.tmp / "missing", self.root, source, alias):
            with self.subTest(path=path):
                code, result = self.compare(source, path)
                self.assertNotEqual(code, wb.EXIT_OK)
                self.assertIn("error", result)
                self.assertNotIn(str(self.tmp), str(result))

    def test_both_packages_route_explicit_requests_before_the_default_fallback(self):
        packager = load_tool("package_skills", "package-skills.py")
        packager.build_multi(self.tmp)
        packager.build_single(self.tmp)
        for package, reference in (("multi/arch-orchestrator", "commit-modes.md"),
                                   ("single/arch-workbench", "references/arch-orchestrator-commit-modes.md")):
            folder = self.tmp / package
            with self.subTest(package=package):
                self.assertEqual(packager.check_package(folder), [])
                skill = (folder / "SKILL.md").read_text(encoding="utf-8")
                modes = (folder / reference).read_text(encoding="utf-8")
                self.assertLess(skill.index("agent-mediated"), skill.index("**draft mode**"))
                self.assertLess(modes.index("draft-only or output-only"), modes.index("mediated check"))
                self.assertLess(modes.index("mediated check"), modes.index("| Cowork can write"))
                self.assertIn("never fall back", modes.lower())
                self.assertIn("cloudVerified", modes)
                check = subprocess.run([sys.executable, "-B", str(folder / "scripts/workbench.py"),
                                        "mediated", "check"], capture_output=True, text=True)
                self.assertEqual(check.returncode, wb.EXIT_FAIL, check.stderr)
                self.assertEqual(json.loads(check.stdout)["status"], "unsupported")

    def test_matching_uploads_with_the_manifest_last_are_not_a_cycle_save(self):
        folder, sent, received = (self.tmp / name for name in ("task-folder", "sent", "received"))
        for path in (folder, sent, received):
            path.mkdir()
        before = wb.package_files(self.root)
        for name in ("brief.md", "answers.json", "project-manifest.json"):
            (sent / name).write_bytes(name.encode())
            (received / name).write_bytes(name.encode())
            code, result = self.compare(sent / name, received / name)
            self.assertEqual((code, result["status"], result["cloudVerified"]), (wb.EXIT_OK, "bytes-match", False))
        code, result = self.cli("mediated", "check")
        self.assertEqual((code, result["status"], result["cloudVerified"]), (wb.EXIT_FAIL, "unsupported", False))
        self.assertNotIn("folder", str(result).lower())
        self.assertEqual(list(folder.iterdir()), [])
        self.assertEqual(before, wb.package_files(self.root))

    def test_each_kind_of_access_has_its_own_limits_and_next_step(self):
        root = TOOLS.parent
        for path, heading in ((root / "skills/arch-orchestrator/commit-modes.md", "### Say what this access allows"),
                              (root / "docs/operating-guide.md", "## Know how you can save")):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                level = heading.split()[0]
                section = text.split(heading)[1].split(f"\n{level} ")[0]
                rows = [[cell.strip() for cell in line.strip("|").split("|")]
                        for line in section.splitlines() if line.startswith("| **")]
                self.assertEqual([row[0].split("**")[1] for row in rows],
                                 ["Attached writable task folder", "Link or cloud reference without a folder",
                                  "Read-only copy", "Cowork's own file tools"])
                self.assertTrue(all(len(row) == 4 and all(row) for row in rows))
                self.assertTrue(all("synced desktop handoff" in row[3].lower() for row in rows[1:]))
                self.assertIn("save a cycle", rows[3][2])
                rules, whole = " ".join(section.split()), " ".join(text.split())
                for part in ("task folder says nothing about the connector", "isn't a mounted folder",
                             "direct save only when its support is verified", "Uploading files is never a save",
                             "isn't an atomic replacement, an exclusive lock or one save of several files"):
                    self.assertIn(part, rules)
                for part in ("approval card's details", "can need its own", "If the name already exists, stop",
                             "separate read of the synced copy"):
                    self.assertIn(part, whole)


class OnboardingCase(ProjectCase):
    stage = "onboarded"

    def setUp(self):
        super().setUp()
        self.target = {"driveId": "test-drive", "folderId": "new-folder", "revision": "rev-1",
                       "private": True, "exclusive": True, "complete": True, "items": [],
                       "onboardingBy": "Test Operator"}

    def prepare(self, **overrides):
        return wb.prepare_mediated_onboarding(self.project, {**self.target, **overrides})


class MediatedOnboarding(OnboardingCase):
    def test_complete_rehearsal_inventory_is_bound_to_target_and_manifest_last(self):
        before = wb.package_files(self.root)
        result = self.prepare()
        self.assertEqual(result["status"], "rehearsal-only")
        self.assertFalse(result["cloudVerified"])
        self.assertEqual(result["recordId"], self.project.require_manifest()["project"]["recordId"])
        self.assertEqual(result["cycle"], "C000")
        self.assertEqual(result["target"], self.target)
        entries = result["entries"]
        self.assertEqual(entries[-1]["path"], wb.MANIFEST)
        self.assertEqual({e["path"] for e in entries if e["group"] == "folders"},
                         {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_dir()})
        self.assertTrue(all(e["condition"] == "absent" for e in entries))
        files = [e for e in entries if e["group"] != "folders"]
        self.assertEqual({e["path"]: e["sha256"] for e in files}, before)
        self.assertEqual(len(files), len(before))
        for entry in files:
            self.assertEqual(entry["bytes"], self.project.path(entry["path"]).stat().st_size)
        self.assertEqual(wb.package_files(self.root), before)
        request = {k: v for k, v in result.items() if k not in ("status", "cloudVerified", "binding")}
        self.assertEqual(result["binding"], wb._fingerprint(request))
        request["target"]["folderId"] = "different-folder"
        self.assertNotEqual(result["binding"], wb._fingerprint(request))
        self.assertEqual(self.target["folderId"], "new-folder")

    def test_incomplete_or_occupied_target_never_means_empty(self):
        for change in ({"items": ["existing"]}, {"items": None}, {"complete": False}, {"complete": 1},
                       {"private": False}, {"exclusive": False}, {"driveId": ""}, {"folderId": " "},
                       {"revision": None}, {"onboardingBy": "user"}):
            with self.subTest(change=change), self.assertRaises(wb.WorkbenchError):
                self.prepare(**change)

    def test_non_test_busy_or_incomplete_candidate_is_refused(self):
        original = self.project.require_manifest()
        for section, change in (("project", {"testRecord": False}), ("state", {"currentCycle": "C001"}),
                                ("state", {"readiness": "not-ready"}), ("buildId", None)):
            manifest = self.project.require_manifest()
            if change is None:
                manifest[section] = "0" * 64
            else:
                manifest[section].update(change)
            self.project.save_manifest(manifest)
            with self.subTest(section=section), self.assertRaises(wb.WorkbenchError):
                self.prepare()
            # Restore the synthetic fixture, not a shared write through the deliberately invalid mapping.
            wb.write_json(self.project.path(wb.MANIFEST), original)
        wb.acquire_lock(self.project, "Other Operator")
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()
        wb.release_lock(self.project, "Other Operator")
        self.project.path("11-Cycle-History/C000/cycle.json").unlink()
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()

    def test_linked_and_temporary_files_cannot_enter_the_inventory(self):
        os.link(self.project.path(wb.BRIEF), self.project.path("01-Evidence/linked.md"))
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()
        self.project.path("01-Evidence/linked.md").unlink()
        self.project.path("01-Evidence/stale.tmp-workbench").write_bytes(b"partial")
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()

    def test_rejects_nonportable_and_colliding_names(self):
        for name in ("../escape.md", "C:/record.md", "/absolute.md", "a\\b.md", "a/./b.md",
                     "a//b.md", "a/b.md ", "a/name:stream.md"):
            with self.subTest(name=name), self.assertRaises(wb.WorkbenchError):
                wb.mediated_path_key(name)
        self.assertEqual(wb.mediated_path_key("a/Report.md"), wb.mediated_path_key("A/report.md"))

    def test_rejects_duplicate_listing_and_unexpected_empty_directory(self):
        children = list(self.root.iterdir())
        with patch.object(type(self.root), "iterdir", return_value=iter([children[0], children[0]])), \
                self.assertRaisesRegex(wb.WorkbenchError, "colliding"):
            self.prepare()
        (self.root / "unexpected").mkdir()
        with self.assertRaisesRegex(wb.WorkbenchError, "unexpected"):
            self.prepare()

    def test_detects_changes_while_validating_the_candidate(self):
        def change_after_lint(project):
            result = original_lint(project)
            project.path(wb.BRIEF).write_bytes(b"changed after validation")
            return result

        original_lint = wb.lint_tree
        with patch.object(wb, "lint_tree", change_after_lint), self.assertRaisesRegex(wb.WorkbenchError, "changed"):
            self.prepare()


def listed_items(root):
    items = []
    for index, path in enumerate(sorted(root.rglob("*"))):
        item = {"path": path.relative_to(root).as_posix(), "itemId": f"item-{index}", "version": "v1",
                "kind": "folder" if path.is_dir() else "file"}
        if path.is_file():
            item.update(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        items.append(item)
    return items


class RehearsalStore:
    """Act as Cowork with an isolated, create/replace-conditional file store."""

    def __init__(self, request, candidate, store, base=None):
        self.candidate, self.store = candidate, store
        self.items = {item["path"]: dict(item) for item in request["target"]["items"]}
        if base is not None:
            shutil.copytree(base, store)
        elif self.items:
            raise AssertionError("an update needs the original base contents")
        self.owner = request["operator"]
        self.base = request["target"]["revision"]
        self.receipt = None
        self.writes = []

    def respond(self, command):
        response = {**command, "ok": True}
        action = command["action"]
        if action == "inventory":
            response.update(complete=True, items=copy.deepcopy(list(self.items.values())), private=True,
                            exclusive=True, owner=self.owner, baseRevision=self.base, receipt=self.receipt)
            return response
        rel = command["path"]
        saved = self.store / rel
        if action == "write":
            previous = self.items.get(rel)
            condition = {k: previous[k] for k in ("itemId", "version")} if previous else "absent"
            if command["condition"] != condition:
                raise AssertionError("unexpected create or replacement")
            item = {"path": rel, "kind": command["kind"], "version": "v2",
                    "itemId": previous["itemId"] if previous else f"created-{len(self.items)}"}
            if item["kind"] == "folder":
                saved.mkdir(parents=True)
            else:
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.candidate.path(rel), saved)
                item.update(bytes=saved.stat().st_size, sha256=wb._digest(saved))
            self.items[rel] = item
            self.writes.append(rel)
            response.update(itemId=item["itemId"], version=item["version"])
            self.receipt = response
        elif action == "read":
            response.update(self.items[rel])
            response.update(fresh=True, versionBound=True)
            if self.items[rel]["kind"] == "file":
                response["download"] = saved
        else:
            raise AssertionError(f"unexpected action {action}")
        return response


def exercise(request, candidate, edit=None, steps=None, *, base=None):
    flow = wb.rehearse_mediated_save(request, candidate)
    with tempfile.TemporaryDirectory() as tmp:
        store = RehearsalStore(request, candidate, Path(tmp) / "store", base)
        command = next(flow)
        while True:
            if steps is not None:
                steps.append(command)
            response = store.respond(command)
            if edit is not None:
                edit(command, response)
            try:
                command = flow.send(response)
            except StopIteration as done:
                return done.value


class MediatedInitialReadback(OnboardingCase):
    def test_record_reference_is_stable_for_retries_but_distinguishes_same_cycle(self):
        first = exercise(self.prepare(), self.project)
        repeated = exercise(self.prepare(revision="new-listing"), self.project)
        manifest = self.project.require_manifest()
        manifest["project"]["recordId"] = "b" * 32
        self.project.save_manifest(manifest)
        other = exercise(self.prepare(), self.project)
        self.assertEqual(first["cycle"], other["cycle"])
        self.assertEqual(first["recordRef"], repeated["recordRef"])
        self.assertNotEqual(first["recordRef"], other["recordRef"])
        self.assertRegex(first["recordRef"], r"^[a-f0-9]{16}$")
        for private in (manifest["project"]["recordId"], manifest["project"]["name"], str(self.root),
                        self.target["driveId"], self.target["folderId"], self.target["onboardingBy"], "https://"):
            self.assertNotIn(private, str(other))

    def test_onboarding_rehearsal_creates_each_item_once_and_never_reports_cloud_success(self):
        request = self.prepare()
        steps = []
        result = exercise(request, self.project, steps=steps)
        self.assertEqual(result["status"], "rehearsed")
        self.assertFalse(result["cloudVerified"])
        files = {e["path"] for e in request["entries"] if e["group"] != "folders"}
        self.assertEqual([s["action"] for s in steps], ["inventory"] + ["write", "read"] * (len(request["entries"]) - 1)
                         + ["inventory", "write", "read", "inventory"] + ["read"] * len(files))
        self.assertEqual(steps[-len(files) - 3]["path"], wb.MANIFEST)
        self.assertEqual({s["path"] for s in steps[-len(files):]}, files)
        self.assertEqual(result["checked"], len(request["entries"]))
        self.assertEqual(len({s["nonce"] for s in steps}), len(steps))

    def test_duplicate_item_or_early_manifest_is_not_an_onboarding_save(self):
        request = self.prepare()
        first = request["entries"][0]["path"]
        for key, value in (("itemId", "created-0"), ("path", wb.MANIFEST)):
            def substitute(step, response):
                if step["action"] == "write" and step["path"] != first:
                    response[key] = value
            with self.subTest(key=key), self.assertRaises(wb.WorkbenchError):
                exercise(request, self.project, substitute)


class UpdateCase(ProjectCase):
    def setUp(self):
        super().setUp()
        self.work = self.start_cycle("Test Operator")
        self.work.path("01-Evidence/snapshots/swatch.ppm").write_bytes(b"P6\n1 1\n255\n\x00\xff\x80")
        review_and_pack(self.work)
        self.target = {"driveId": "test-drive", "folderId": "record-folder", "revision": "rev-2",
                       "private": True, "exclusive": True, "complete": True, "items": listed_items(self.root)}
        self.review = self.review_evidence()
        self.summary = wb.mediated_update_summary(self.project, self.work, self.target, self.review)
        self.confirmation = {"checkpoint": "CP8", "source": "human", "by": "Test Operator",
                             "decision": "confirm", "summary": wb._fingerprint(self.summary)}

    def review_evidence(self):
        marker = wb.read_json(self.work.root / wb.WORK_MARKER)
        folder = self.work.path("08-Reviews/C001")
        return {"reviewer": "Independent Reviewer", "runId": "review-run",
                "workId": marker["workId"], "cycle": "C001", "recordId": marker["recordId"],
                "inputs": wb._fingerprint(wb.read_json(folder / "review.json")["reviewedInputs"]),
                "outcome": wb._digest(folder / "review.json"), "report": wb._digest(folder / "review-report.md")}

    def prepare(self, **changes):
        return wb.prepare_mediated_update(self.project, self.work, self.target, self.review,
                                          {**self.confirmation, **changes})


class MediatedUpdate(UpdateCase):
    def test_confirmed_update_produces_only_isolated_manifest_last_candidate(self):
        before = wb.package_files(self.root), wb.package_files(self.work.root)
        with self.prepare() as (request, candidate):
            self.assertEqual(request["status"], "rehearsal-only")
            self.assertFalse(request["cloudVerified"])
            self.assertEqual(request["baseCycle"], "C000")
            self.assertEqual(request["operationId"], self.summary["mediated"]["operationId"])
            self.assertEqual(request["workId"], self.review["workId"])
            self.assertEqual(request["review"], self.review)
            self.assertEqual(request["confirmation"], self.confirmation)
            self.assertEqual(request["snapshot"], wb._snapshot(self.work, "C001"))
            self.assertEqual(request["entries"][-1]["path"], wb.MANIFEST)
            by_path = {e["path"]: e for e in request["entries"]}
            old = next(i for i in self.target["items"] if i["path"] == wb.MANIFEST)
            self.assertEqual(by_path[wb.MANIFEST]["condition"], {"itemId": old["itemId"], "version": "v1"})
            self.assertEqual(by_path["11-Cycle-History/C001/cycle.json"]["condition"], "absent")
            self.assertEqual(candidate.cycle_record("C001")["publishedWorkId"], request["workId"])
            self.assertFalse(wb.lock_status(candidate)["heldBy"])
            self.assertEqual(set(wb.changed_files(self.project, candidate)),
                             {e["path"] for e in request["entries"] if e["group"] != "folders"})
            for entry in request["entries"]:
                if entry["group"] != "folders":
                    self.assertEqual(entry["sha256"], wb._digest(candidate.path(entry["path"])))
        self.assertFalse(candidate.root.exists())
        self.assertEqual(before, (wb.package_files(self.root), wb.package_files(self.work.root)))

    def test_review_requires_separate_run_and_matching_input_and_delivery(self):
        for change in ({"reviewer": "  TEST   Operator "}, {"runId": self.review["workId"]}, {"runId": ""},
                       {"report": "substituted"}, {"outcome": "other"}, {"inputs": "stale"},
                       {"recordId": "other"}, {"cycle": "C002"}, {"workId": "stale"}):
            with self.subTest(change=change), self.assertRaises(wb.WorkbenchError):
                wb.mediated_update_summary(self.project, self.work, self.target, {**self.review, **change})
        with self.assertRaises(wb.WorkbenchError):
            wb.mediated_update_summary(self.project, self.work, self.target, {})

    def test_confirm_only_the_exact_displayed_summary_as_the_original_human(self):
        for change in ({"source": "scripted"}, {"decision": "skip"}, {"by": "Other Person"},
                       {"checkpoint": "CP6"}, {"summary": None}, {"summary": "different"}):
            with self.subTest(change=change), self.assertRaises(wb.WorkbenchError), self.prepare(**change):
                self.fail("unexpected candidate")
        self.review["runId"] = "substitute"
        with self.assertRaises(wb.WorkbenchError), self.prepare():
            self.fail("changed review must invalidate CP8")

    def test_remote_inventory_and_base_must_be_complete_and_unchanged(self):
        for field, value in (("version", ""), ("itemId", ""), ("path", "../outside")):
            target = copy.deepcopy(self.target)
            target["items"][0][field] = value
            with self.subTest(field=field), self.assertRaises(wb.WorkbenchError):
                wb.mediated_update_summary(self.project, self.work, target, self.review)
        for items in (self.target["items"][:-1], self.target["items"] * 2):
            with self.assertRaises(wb.WorkbenchError):
                wb.mediated_update_summary(self.project, self.work, {**self.target, "items": items}, self.review)
        self.project.path(wb.BRIEF).write_bytes(b"changed base")
        with self.assertRaises(wb.WorkbenchError), self.prepare():
            self.fail("changed base must not be overwritten")

    def test_scripted_fix_route_does_not_clear_a_blocker(self):
        fid = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "blocking", "dimension": "evidence",
            "description": "Permission unproven", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "Delay"})["id"]
        deliver_review(self.work)
        disposition_card(self.work, fid, "Test Operator", 2, source="scripted")
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            wb.mediated_update_summary(self.project, self.work, self.target, self.review_evidence())

    def test_target_and_pending_changes_need_a_fresh_summary(self):
        self.target["revision"] = "new"
        with self.assertRaises(wb.WorkbenchError), self.prepare():
            self.fail("changed target must not publish")
        self.target["revision"] = "rev-2"
        self.work.path(wb.BRIEF).write_bytes(b"after review")
        with self.assertRaises(wb.WorkbenchError), self.prepare():
            self.fail("changed work must not publish")


class MediatedReadback(UpdateCase):
    def test_update_verifies_manifest_after_every_change_and_checks_final_inventory(self):
        steps = []
        with self.prepare() as (request, candidate):
            result = exercise(request, candidate, steps=steps, base=self.root)
            self.assertEqual(result["status"], "rehearsed")
            self.assertFalse(result["cloudVerified"])
            self.assertEqual(result["cycle"], "C001")
            self.assertRegex(result["recordRef"], r"^[a-f0-9]{16}$")
            self.assertNotIn(request["recordId"], str(result))
            self.assertEqual([s["path"] for s in steps if s["action"] == "write"],
                             [entry["path"] for entry in request["entries"]])
            final = next(i for i, s in enumerate(steps) if s.get("phase") == "final")
            self.assertEqual([s["action"] for s in steps[final - 2:final]], ["write", "read"])
            self.assertEqual(steps[final - 1]["path"], wb.MANIFEST)
            files = {p.relative_to(candidate.root).as_posix() for p in candidate.root.rglob("*") if p.is_file()}
            self.assertCountEqual([s["path"] for s in steps[final + 1:] if s["action"] == "read"], files)
            self.assertEqual(result["checked"], len(files | {e["path"] for e in request["entries"]}))
            self.assertEqual(len({s["nonce"] for s in steps}), len(steps))

    def test_concurrent_change_after_readback_blocks_manifest_request(self):
        def advance_version(step, response):
            if step.get("phase") == "before-manifest":
                next(i for i in response["items"] if i["path"].endswith(".ppm"))["version"] = "other"

        steps = []
        with self.prepare() as (request, candidate):
            with self.assertRaises(wb.WorkbenchError):
                exercise(request, candidate, advance_version, steps, base=self.root)
        self.assertNotIn(wb.MANIFEST, [s.get("path") for s in steps])

    def test_invalid_readback_stops_before_manifest(self):
        with self.prepare() as (request, candidate):
            for key, value in (("driveId", "wrong"), ("folderId", "wrong"), ("operationId", "old"),
                               ("binding", "substituted"), ("nonce", "cached"), ("path", "other.md"),
                               ("itemId", "another"), ("version", "old"), ("version", None),
                               ("kind", "folder"), ("download", None), ("bytes", -1), ("sha256", "changed"),
                               ("ok", False), ("fresh", False), ("versionBound", False)):
                steps = []

                def change(step, response):
                    if step["action"] == "read" and "download" in response:
                        response[key] = value

                with self.subTest(key=key, value=value), self.assertRaises(wb.WorkbenchError):
                    exercise(request, candidate, change, steps, base=self.root)
                self.assertNotIn(wb.MANIFEST, [s.get("path") for s in steps])

    def test_original_bytes_not_a_claim_digest_or_copied_source_are_needed(self):
        with self.prepare() as (request, candidate):
            for fault in ("corrupt", "source", "missing"):
                def substitute(step, response):
                    if "download" not in response:
                        return
                    if fault == "corrupt":
                        response["download"].write_bytes(b"wrong bytes")
                    elif fault == "source":
                        response["download"] = candidate.path(step["path"])
                    else:
                        response.pop("download")

                with self.subTest(fault=fault), self.assertRaises(wb.WorkbenchError):
                    exercise(request, candidate, substitute, base=self.root)

    def test_replacement_must_preserve_item_and_advance_expected_version(self):
        with self.prepare() as (request, candidate):
            for key, value in (("itemId", "different-file"), ("version", "v1"), ("condition", "absent")):
                def conflict(step, response):
                    if step["action"] == "write" and step["condition"] != "absent":
                        response[key] = value

                with self.subTest(key=key), self.assertRaises(wb.WorkbenchError):
                    exercise(request, candidate, conflict, base=self.root)

    def test_whole_record_is_checked_even_after_matching_manifest(self):
        with self.prepare() as (request, candidate):
            for fault in ("partial", "missing", "duplicate", "unexpected", "changed"):
                def change_inventory(step, response):
                    if step["action"] != "inventory" or step.get("phase") != "final":
                        return
                    items = response["items"]
                    if fault == "partial":
                        response["complete"] = False
                    elif fault == "missing":
                        items.pop()
                    elif fault == "duplicate":
                        items.append(items[0])
                    elif fault == "unexpected":
                        items.append({**items[0], "path": "other"})
                    else:
                        next(i for i in items if i["path"] == wb.MANIFEST)["version"] = "v3"

                with self.subTest(fault=fault), self.assertRaises(wb.WorkbenchError):
                    exercise(request, candidate, change_inventory, base=self.root)

    def test_plan_substitution_or_changed_candidate_never_starts_a_write(self):
        with self.prepare() as (request, candidate):
            modified = copy.deepcopy(request)
            modified["entries"].reverse()
            steps = []
            with self.assertRaises(wb.WorkbenchError):
                exercise(modified, candidate, steps=steps, base=self.root)
            manifest = candidate.require_manifest()
            manifest["state"]["lock"]["heldBy"] = "Other Operator"
            candidate.save_manifest(manifest)
            with self.assertRaises(wb.WorkbenchError):
                exercise(request, candidate, steps=steps, base=self.root)
            self.assertEqual(steps, [])


class MediatedRecovery(UpdateCase):
    def setUp(self):
        super().setUp()
        with self.prepare() as (request, candidate):
            wb.write_json(self.tmp / "request.json", request)
            shutil.copytree(candidate.root, self.tmp / "candidate")
        self.candidate = wb.Project(self.tmp / "candidate")
        self.request = wb.read_json(self.tmp / "request.json")
        self.journal = self.tmp / "progress.json"
        self.store = RehearsalStore(self.request, self.candidate, self.tmp / "store", self.root)

    def flow(self, *, resume=False, operator="Test Operator", progress=None):
        options = {}
        if resume:
            options.update(operator=operator, progress=wb.read_json(self.journal) if progress is None else progress)
        return wb.rehearse_mediated_save(wb.read_json(self.tmp / "request.json"), wb.Project(self.candidate.root),
                                         checkpoint=lambda state: wb.write_json(self.journal, state), **options)

    def advance(self, flow, until=None):
        action = next(flow)
        while True:
            if until and until(action):
                return action
            try:
                action = flow.send(self.store.respond(action))
            except StopIteration as done:
                return done.value

    def assert_interrupted(self, error, stage, checked):
        details = error.details
        self.assertIsInstance(details, dict)
        self.assertEqual(details["status"], "interrupted")
        self.assertFalse(details["cloudVerified"])
        self.assertEqual(details["stage"], stage)
        self.assertEqual(details["checked"], checked)
        self.assertIn("reconcile", details["next"])
        for private in (str(self.tmp), self.request["operator"], self.request["recordId"],
                        self.request["operationId"], self.request["target"]["folderId"], "https://"):
            self.assertNotIn(private, str(error) + str(details))

    def test_interrupted_read_excludes_unverified_write_and_preserves_checkpoint(self):
        flow = self.flow()
        read = self.advance(flow, lambda c: c["action"] == "read" and c["kind"] == "file")
        before = self.journal.read_bytes()
        written = self.store.writes.copy()
        self.assertGreater(len(written), 1)
        with self.assertRaises(wb.WorkbenchError) as caught:
            flow.send({**read, "ok": False, "error": "https://private.example/"})
        self.assert_interrupted(caught.exception, "read-back", len(written) - 1)
        self.assertEqual(self.journal.read_bytes(), before)
        self.assertEqual(self.store.writes, written)

    def test_read_interruptions_distinguish_missing_evidence_and_download_without_private_details(self):
        private = "private-payload-123"
        for fault, reason in (("version", "missing-evidence"), ("unbound", "missing-evidence"),
                              ("absent", "missing-download"), ("missing-file", "missing-download"),
                              ("other", "verification-failed")):
            with self.subTest(fault=fault):
                self.store = RehearsalStore(self.request, self.candidate, self.tmp / fault, self.root)
                flow = self.flow()
                read = self.advance(flow, lambda c: c["action"] == "read" and c["kind"] == "file")
                response = self.store.respond(read)
                if fault == "version":
                    response.pop("version")
                elif fault == "unbound":
                    response["versionBound"] = False
                elif fault == "absent":
                    response.pop("download")
                elif fault == "missing-file":
                    response["download"] = self.tmp / private
                before = self.journal.read_bytes()
                with self.assertRaises(wb.WorkbenchError) as caught:
                    if fault == "other":
                        flow.throw(OSError(f"missing-download {self.tmp} {private} https://private.example/"))
                    else:
                        flow.send(response)
                error = caught.exception
                self.assert_interrupted(error, "read-back", len(self.store.writes) - 1)
                self.assertEqual(error.details["reason"], reason)
                visible = json.dumps(error.details) + "".join(traceback.format_exception(error))
                for secret in (private, read["path"], read["itemId"], read["nonce"], str(self.tmp), "https://"):
                    self.assertNotIn(secret, visible)
                self.assertEqual(self.journal.read_bytes(), before)

    def test_lost_recovery_evidence_never_reports_unchecked_prefix_as_verified(self):
        self.advance(self.flow(), lambda c: c["action"] == "read" and c["kind"] == "file")
        saved = self.journal.read_bytes()
        written = self.store.writes.copy()
        self.store.receipt = None
        damaged = wb.read_json(self.journal)
        damaged["prefix"] *= 2
        for progress in (damaged, None):
            with self.assertRaises(wb.WorkbenchError) as caught:
                self.advance(self.flow(resume=True, progress=progress))
            self.assert_interrupted(caught.exception, "recovery", 0)
            self.assertEqual(self.journal.read_bytes(), saved)
            self.assertEqual(self.store.writes, written)

    def test_final_inventory_failure_is_distinct_from_verified_individual_reads(self):
        flow = self.flow()
        final = self.advance(flow, lambda c: c.get("phase") == "final")
        saved = self.journal.read_bytes()
        with self.assertRaises(wb.WorkbenchError) as caught:
            flow.send({**self.store.respond(final), "items": []})
        self.assert_interrupted(caught.exception, "final-inventory", len(self.request["entries"]))
        self.assertEqual(caught.exception.details["reason"], "verification-failed")
        self.assertEqual(self.journal.read_bytes(), saved)
        self.assertEqual(self.store.writes.count(wb.MANIFEST), 1)

    def test_final_read_rejects_missing_or_corrupt_unchanged_files_behind_matching_metadata(self):
        for index, (rel, fault) in enumerate((("11-Cycle-History/C000/cycle.json", "missing"),
                                              (wb.RACI, "corrupt"), (wb.RACI, "unbound"),
                                              (wb.RACI, "cached"), (wb.RACI, "wrong-version"))):
            with self.subTest(rel=rel, fault=fault):
                self.store = RehearsalStore(self.request, self.candidate, self.tmp / f"store-{index}", self.root)
                flow = self.flow()
                final = self.advance(flow, lambda c: c.get("phase") == "final")
                listing = self.store.respond(final)
                self.assertNotIn(rel, self.store.writes)
                saved = self.store.store / rel
                self.assertEqual(saved.read_bytes(), self.project.path(rel).read_bytes())
                if fault == "missing":
                    saved.unlink()
                elif fault == "corrupt":
                    data = saved.read_bytes()
                    saved.write_bytes(bytes([data[0] ^ 1]) + data[1:])
                checked = set(self.store.writes)
                with self.assertRaises(wb.WorkbenchError) as caught:
                    response = listing
                    while True:
                        read = flow.send(response)
                        self.assertEqual(read["action"], "read")
                        response = self.store.respond(read)
                        if read["path"] == rel:
                            if fault == "unbound":
                                response["versionBound"] = False
                            elif fault == "cached":
                                response["fresh"] = False
                            elif fault == "wrong-version":
                                response["version"] = "stale"
                        else:
                            checked.add(read["path"])
                self.assert_interrupted(caught.exception, "read-back", len(checked))
                self.assertEqual(self.store.writes.count(wb.MANIFEST), 1)

    def test_lost_reply_at_every_write_reloads_original_work_and_never_duplicates(self):
        flow = self.flow()
        paths = [entry["path"] for entry in self.request["entries"]]
        for rel in paths:
            action = self.advance(flow, lambda c: c["action"] == "write")
            self.assertEqual(action["path"], rel)
            self.assertEqual(wb.read_json(self.journal)["outstanding"]["nonce"], action["nonce"])
            self.store.respond(action)
            flow.close()
            flow = self.flow(resume=True)
        result = self.advance(flow)
        self.assertTrue(result["alreadyCompleted"])
        self.assertEqual(result["status"], "rehearsed")
        self.assertFalse(result["cloudVerified"])
        self.assertEqual(len(wb.read_json(self.journal)["prefix"]), len(paths))
        repeated = self.advance(self.flow(resume=True))
        self.assertTrue(repeated["alreadyCompleted"])
        self.assertEqual(result["recordRef"], repeated["recordRef"])
        expected = set(paths) | {p for p, item in self.store.items.items() if item["kind"] == "file"}
        self.assertEqual(result["checked"], len(expected))
        self.assertEqual(repeated["checked"], len(expected))
        self.assertFalse(repeated["cloudVerified"])
        self.assertEqual(self.store.writes, paths)

    def test_interruption_before_dispatch_needs_evidence_of_non_delivery(self):
        action = self.advance(self.flow(), lambda c: c["action"] == "write")
        saved = self.journal.read_bytes()
        for receipt in (None, {**action, "ok": False}, {**action, "nonce": "other", "notApplied": True}):
            self.store.receipt = receipt
            with self.assertRaises(wb.WorkbenchError):
                self.advance(self.flow(resume=True))
            self.assertEqual(self.journal.read_bytes(), saved)
            self.assertEqual(self.store.writes, [])
        # Interrupt before each dispatch and retry only that definitely unissued operation.
        for entry in self.request["entries"]:
            self.assertEqual(action["path"], entry["path"])
            self.store.receipt = {**action, "ok": False, "notApplied": True}
            flow = self.flow(resume=True)
            retry = self.advance(flow, lambda c: c["action"] == "write")
            self.assertEqual(retry["path"], action["path"])
            self.assertNotEqual(retry["nonce"], action["nonce"])
            read = flow.send(self.store.respond(retry))
            self.assertEqual(read["action"], "read")
            try:
                action = flow.send(self.store.respond(read))
                while action["action"] in ("inventory", "read"):
                    action = flow.send(self.store.respond(action))
            except StopIteration as done:
                result = done.value
                break
            flow.close()
        self.assertEqual(result["status"], "rehearsed")
        self.assertEqual(self.store.writes, [e["path"] for e in self.request["entries"]])

    def test_failed_checkpoint_stops_before_dispatch(self):
        def fail(_state):
            raise OSError("journal unavailable")

        with self.assertRaisesRegex(wb.WorkbenchError, "checkpoint"):
            self.advance(wb.rehearse_mediated_save(self.request, self.candidate, checkpoint=fail))
        self.assertEqual(self.store.writes, [])

    def test_resume_after_acknowledgment_requires_the_same_saved_version(self):
        self.advance(self.flow(), lambda c: c["action"] == "read")
        saved = self.journal.read_bytes()
        original = self.store.receipt
        self.store.receipt = {**original, "version": "v3"}
        with self.assertRaises(wb.WorkbenchError):
            self.advance(self.flow(resume=True))
        self.assertEqual(self.journal.read_bytes(), saved)
        self.store.receipt = original
        self.assertEqual(self.advance(self.flow(resume=True))["status"], "rehearsed")
        self.assertEqual(self.store.writes, [e["path"] for e in self.request["entries"]])

    def test_resume_refuses_lost_or_mismatched_state_and_competing_writer(self):
        self.advance(self.flow(), lambda c: c["action"] == "read")
        saved = self.journal.read_bytes()
        progress = wb.read_json(self.journal)
        for change in ({}, {**progress, "binding": "other"}, {**progress, "outstanding": None},
                       {**progress, "prefix": ["not verified"]}):
            with self.assertRaises(wb.WorkbenchError):
                next(self.flow(resume=True, progress=change))
        with self.assertRaises(wb.WorkbenchError):
            next(self.flow(resume=True, operator="Other Operator"))
        for prop, value in (("owner", "Other Operator"), ("base", "different-revision")):
            with patch.object(self.store, prop, value), self.assertRaises(wb.WorkbenchError):
                self.advance(self.flow(resume=True))
        self.assertEqual(self.journal.read_bytes(), saved)
        self.assertEqual(len(self.store.writes), 1)

    def test_contradictory_acknowledgment_preserves_last_verified_boundary(self):
        flow = self.flow()
        write = self.advance(flow, lambda c: c["action"] == "write" and len(self.store.writes) == 1)
        response = self.store.respond(write)
        with self.assertRaises(wb.WorkbenchError):
            flow.send({**response, "notApplied": True})
        state = wb.read_json(self.journal)
        self.assertEqual(len(state["prefix"]), 1)
        self.assertEqual(state["outstanding"]["nonce"], write["nonce"])
        self.assertNotIn("itemId", state["outstanding"])

    def test_read_back_verified_prefix_again_before_any_new_writes(self):
        def pause(command):
            return command["action"] == "write" and any(rel.endswith(".ppm") for rel in self.store.writes)
        pending = self.advance(self.flow(), pause)
        self.store.receipt = {**pending, "ok": False, "notApplied": True}
        count = len(self.store.writes)
        saved = self.journal.read_bytes()
        path = next(p for p in self.store.writes if p.endswith(".ppm"))
        (self.store.store / path).write_bytes(b"corrupted despite matching metadata")
        with self.assertRaises(wb.WorkbenchError):
            self.advance(self.flow(resume=True))
        self.assertEqual(len(self.store.writes), count)
        self.assertEqual(self.journal.read_bytes(), saved)

    def test_already_published_same_number_different_work_never_counts(self):
        self.advance(self.flow())
        before = self.store.writes.copy()
        cycle = self.store.store / "11-Cycle-History/C001/cycle.json"
        wb.write_json(cycle, {**wb.read_json(cycle), "publishedWorkId": "different"})
        with self.assertRaises(wb.WorkbenchError):
            self.advance(self.flow(resume=True))
        self.assertEqual(self.store.writes, before)

    def test_initial_inventory_prevents_start_over_partial_work(self):
        self.advance(self.flow(), lambda c: c["action"] == "read")
        saved = self.journal.read_bytes()
        with self.assertRaises(wb.WorkbenchError):
            self.advance(self.flow())
        self.assertEqual(self.journal.read_bytes(), saved)
        self.assertEqual(len(self.store.writes), 1)
