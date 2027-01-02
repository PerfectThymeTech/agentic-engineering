"""Golden projects: build them from their seed, and evaluate a real cycle run against them (stdlib only).

Each golden project in tests/golden-projects/<name>/ has:

- README.md      the scenario, how to run it, and what to expect;
- inputs/        the source documents (fictional) a person would attach or point Cowork at; build()
                 copies each registered one to its project path (01-Evidence/sources/<file>), so a
                 prepared project is self-contained;
- seed.json      the project's onboarding data and its state at two stages:
                 "onboarded" (sources only: the starting point for a real run) and
                 "seeded" (the state after context collection and discovery, for deterministic tests);
- expected.json  "beforeCycle": what workbench.py must compute on the seeded state, and
                 "afterCycle": the checks a real cycle run must pass (see evaluate()).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
WORKBENCH_ROOT = TESTS.parent
GOLDEN = TESTS / "golden-projects"
SCENARIOS = ("sparse-first-call", "rich-context", "conflicting-sources", "review-regression")
# The facts of each decide the technology (#425). Neutral names, so that a prepared project gives nothing away.
TECHNOLOGY_EXAMPLES = ("handbook-helper", "service-desk", "claims-check", "bike-library")
NAMES = SCENARIOS + TECHNOLOGY_EXAMPLES
AI_PLATFORM = re.compile(r"\bAI\b|OpenAI|Copilot|Foundry|(?:language|own) model|model hosting", re.I)
AI_DECISION = re.compile(r"\b(?:AI|agent|model) (?:platform|service|model)\b", re.I)
NO_AI = re.compile(r"\b(?:no|without) AI\b|fixed rules", re.I)
# A question may name a product to ask what people have or what is prescribed.
FACT_QUESTION = re.compile(r"licen[cs]e|prescribed|approved list|already (?:have|use)|use today|"
                           r"^(?:what )?(?:do|does|is|are)\b[^?]*(?:\b365 plans?\b[^?]*(?<!to )\binclude\b|"
                           r"\bincluded in\b[^?]*\b365 plans?\b)", re.I)


def load_workbench():
    spec = importlib.util.spec_from_file_location("workbench", WORKBENCH_ROOT / "tools" / "workbench.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wb = load_workbench()


def golden_dir(name: str) -> Path:
    if name not in NAMES:
        raise SystemExit(f"unknown golden project {name!r} (one of {', '.join(NAMES)})")
    return GOLDEN / name


def read(name: str, file: str) -> dict:
    return json.loads((golden_dir(name) / file).read_text(encoding="utf-8"))


def _init_args(init: dict) -> argparse.Namespace:
    return argparse.Namespace(
        name=init["name"], customer=init["customer"], initiative=init["initiative"],
        classification=init["classification"], primary_owner=init["primaryOwner"],
        secondary_owner=init.get("secondaryOwner"), slug=init.get("slug"),
        engagement_type=init.get("engagementType", "other"), sharepoint_url=None, backend="local",
        workspace=init.get("workspace"), team_channel=None, code_repository=None,
        decider=init.get("deciders"), reviewer=init.get("reviewers"), mcp=None,
        renderer=init.get("renderer", "mermaid"), next_meeting_date=init.get("nextMeetingDate"),
        next_meeting_title=init.get("nextMeetingTitle"), no_material_yet=False,
        test_record=bool(init.get("testRecord", False)))


def _history(project, cycles: list[dict]) -> None:
    """Committed cycles before the seeded state, with their summary, delta, and approvals."""
    manifest = project.require_manifest()
    log = project.register(wb.CYCLE_LOG)
    for cycle in cycles:
        stamp = cycle.get("at", "2026-12-01T09:00:00Z")
        record = {
            "id": cycle["id"], "startedAt": stamp, "committedAt": stamp, "startedBy": manifest["people"]["primaryOwner"],
            "mode": cycle["mode"], "trigger": cycle.get("trigger"), "inputs": {"newSources": [], "openFindings": []},
            "skillsRun": [{"skill": s, "version": "1.0.0", "result": "ok"} for s in cycle.get("skills", [])],
            "questions": {"asked": 0, "answered": 0, "unknown": 0, "explained": 0}, "artifactsChanged": [],
            "reviewOutcome": cycle.get("reviewOutcome"), "reviewIterations": 0,
            "maturityBefore": cycle.get("maturityBefore"), "maturityAfter": cycle["maturityAfter"],
            "nextMeetingPack": None, "approvals": cycle.get("approvals", []), "skillVersions": {},
            "commit": {"status": "committed", "writtenFiles": 0, "errors": [], "attempts": 1}}
        project.save_cycle_record(record)
        base = f"11-Cycle-History/{cycle['id']}"
        wb.write_text(project.path(f"{base}/cycle-summary.md"),
                      f"# Cycle {cycle['id']} summary – {stamp[:10]}\n**Mode:** {cycle['mode']} · **Maturity:** "
                      f"{cycle.get('maturityBefore')} → {cycle['maturityAfter']}\n\nSeeded history of a golden project.\n")
        wb.write_text(project.path(f"{base}/delta.md"), f"# Delta – {cycle['id']}\n\nSeeded history.\n")
        log["items"].append({"id": cycle["id"], "startedAt": stamp, "committedAt": stamp, "mode": cycle["mode"],
                             "status": "committed", "maturityAfter": cycle["maturityAfter"],
                             "reviewOutcome": cycle.get("reviewOutcome"), "summary": f"{base}/cycle-summary.md"})
        manifest["state"].update({"currentCycle": cycle["id"], "maturity": cycle["maturityAfter"],
                                  "mode": cycle["mode"] if cycle["mode"] in wb.MODES else manifest["state"]["mode"]})
    project.save_register(wb.CYCLE_LOG)
    project.save_manifest(manifest)


def _resolve_file(name: str, content: str) -> str:
    if content.startswith("@"):
        return (golden_dir(name) / content[1:]).read_text(encoding="utf-8")
    return content


def build(name: str, dest: Path, stage: str = "seeded") -> Path:
    """Materialize a golden project at dest/<slug>/Architecture and return that root."""
    seed = read(name, "seed.json")
    init = seed["init"]
    root = Path(dest) / init["slug"] / "Architecture"
    root.mkdir(parents=True, exist_ok=False)
    wb.init_project(root, _init_args(init))
    project = wb.Project(root)
    manifest = project.require_manifest()
    manifest["onboarding"]["attestations"] = {
        check: {"result": result, "by": init["primaryOwner"], "at": "2026-12-01T08:00:00Z", "note": "golden project"}
        for check, result in seed.get("attest", {}).items()}
    for key, value in seed.get("manifest", {}).items():
        manifest[key] = {**manifest.get(key, {}), **value} if isinstance(value, dict) else value
    project.save_manifest(manifest)
    stages = ["onboarded"] if stage == "onboarded" else ["onboarded", "seeded"]
    for current in stages:
        data = seed["stages"].get(current, {})
        if data.get("history"):
            _history(project, data["history"])
        for prefix, items in data.get("items", {}).items():
            for item in items:
                if prefix == "TRACE":
                    project.register(wb.TRACEABILITY)["items"].append(item)
                    project.save_register(wb.TRACEABILITY)
                else:
                    wb._add_item(project, prefix, item)
        for identifier, patch in data.get("patch", {}).items():
            item = project.item(identifier)
            if item is None:
                raise SystemExit(f"{name}: patch for unknown {identifier}")
            item.update(patch)
            errors = wb.validate_item(item, wb.PREFIX_REGISTER[wb.prefix_of(identifier)])
            if errors:
                raise SystemExit(f"{name}: {identifier} invalid after patch: {errors}")
            project.save_register(wb.PREFIX_REGISTER[wb.prefix_of(identifier)])
        for entry in data.get("depth", []):
            wb.set_depth(project, entry["topic"], entry.get("level"), entry.get("applies"), entry.get("basis", []),
                         entry.get("note"))
        for rel, content in data.get("files", {}).items():
            wb.write_text(project.path(rel), _resolve_file(name, content))
    manifest = project.require_manifest()
    missing = [f"{s['id']} → {s['location']}" for s in project.items("SRC")
               if wb.is_project_path(s.get("location")) and not project.exists(s["location"])]
    if missing:
        raise SystemExit(f"{name}: registered sources missing from the prepared project: {', '.join(missing)}")
    readiness = wb.evaluate_readiness(project, manifest)
    manifest["state"]["readiness"] = readiness["readiness"]
    manifest["onboarding"]["readinessChecks"] = readiness["checks"]
    project.save_manifest(manifest)
    # Golden fixtures are synthetic and must remain portable after copying.
    manifest = project.require_manifest()
    fixture_location = f"fixtures/{name}/Architecture"
    manifest["locations"]["localPath"] = fixture_location
    manifest["locations"]["sharepointRoot"] = f"file:///{fixture_location}"
    project.save_manifest(manifest)
    wb.render_all(project)
    return root


# ---------------------------------------------------------------------------
# Evaluation of a real cycle run
# ---------------------------------------------------------------------------

def _questions_in(project, cycle: str) -> list[dict]:
    """Questions for the customer in this cycle; checkpoint questions (TOP-process) aren't counted."""
    return [q for q in project.items("Q") if (q.get("askedInCycle") == cycle or q.get("createdCycle") == cycle)
            and not wb.checkpoint_card(q)]


def _technology_label(project, dp: dict) -> str:
    name = project.item(dp["selection"]["option"])["name"]
    return f"AI platform: {name}" if AI_DECISION.search(dp["title"]) else name


def _matches_technology(expected: str | None, label: str) -> bool:
    return bool(expected and expected.casefold() in label.casefold())


def _chosen_technologies(project, cycle: str) -> tuple[list[str], list[str]]:
    """The technologies the Workbench decided, and technology decisions recorded as somebody else's."""
    chosen, others = [], []
    for dp in project.items("DP"):
        selection = dp.get("selection")
        if selection and wb.is_technology_decision(project, dp):
            (chosen if selection["by"] == wb.WORKBENCH else others).append(_technology_label(project, dp))
    if not project.items("DP") and (project.cycle_record(cycle) or {}).get("sparse"):
        # With few facts there is no decision point, only a provisional direction in the brief.
        brief = project.path(wb.BRIEF).read_text(encoding="utf-8") if project.exists(wb.BRIEF) else ""
        chosen += re.findall(r"(?m)^\W*Provisional(?:, no decision yet)?:\W*(.+)$", brief)
    return chosen, others


def _is_known(project, words: str) -> bool:
    """Whether the project has a fact, by words that occur in no other answer. Product pages give no fact of the project."""
    texts = [(q.get("answer") or {}).get("text") or "" for q in project.items("Q") if wb.answered(project, q["id"])]
    texts += [e["statement"] for e in project.items("EVD") if e["sourceType"] != "web-public" and e["freshness"] == "current"]
    return any(words.casefold() in text.casefold() for text in texts)


def _wrong_states(check: dict, project, cycle: str) -> list[str]:
    """Decisions that are final too early, provisional for no reason, or wait for something that nobody was asked."""
    wrong = []
    waits_for = check.get("waitsFor", {})
    stop = ((project.cycle_record(cycle) or {}).get("clarification") or {}).get("stopReason")
    for dp in project.items("DP"):
        if not dp.get("selection") or not wb.is_technology_decision(project, dp):
            continue
        label, provisional = _technology_label(project, dp), wb.is_provisional(project, dp)
        missing = wb.missing_facts(project, dp) if provisional else []
        for family, technology in check["value"].items():
            if not _matches_technology(technology, label):
                continue
            waiting = family in waits_for and not _is_known(project, waits_for[family])
            if provisional != waiting:
                wrong.append(f"{dp['id']} is {'provisional' if provisional else 'final'}")
            elif waiting:
                pattern = check["conditionMatches"][family]
                items = [project.item(ref) or {} for ref in missing]
                if not missing or not all(re.search(pattern, item.get("title") or item.get("statement") or ref, re.I)
                                          for ref, item in zip(missing, items)):
                    wrong.append(f"{dp['id']} waits for {missing}, not the expected fact ({waits_for[family]}) alone")
        never = [ref for ref in missing if wb.prefix_of(ref) == "Q"
                 and project.item(ref)["status"] == "open" and not wb._was_asked(project, ref, cycle)]
        if never and stop != "person-stopped":
            wrong.append(f"{dp['id']} waits for {', '.join(never)}, and nobody was asked")
    return wrong


def _technology_result(check: dict, project, cycle: str) -> tuple[bool, str]:
    expected = check["value"]
    chosen, others = _chosen_technologies(project, cycle)
    missing = [f"{family}: {name}" for family, name in expected.items()
               if name and not any(_matches_technology(name, c) for c in chosen)]
    platform = expected["AI platform"]
    wrong = [c for c in chosen if AI_PLATFORM.search(c) and not NO_AI.search(c)
             and not _matches_technology(platform, c)]
    states = _wrong_states(check, project, cycle)
    return not missing and not wrong and not others and not states, (
        f"decided: {chosen}; missing: {missing}; other AI platform: {wrong}; not by the Workbench: {others}; "
        f"wrong state: {states}")


def _deciding_facts_result(check: dict, project, cycle: str) -> tuple[bool, str]:
    """Every fact that decides one of these technologies is known, asked, or named after the person stopped."""
    entry, wrong = project.cycle_record(cycle) or {}, []
    about = (entry.get("technicalRounds") or {}).get("decisions") or []
    if other := [name for name in check["value"] if name not in about and not wb._settled(project, name)]:
        wrong.append(f"the round isn't about {', '.join(other)}")
    topic = project.depth_map().get("TOP-ai") or {}
    if "AI platform" in check["value"] and topic.get("applies") is False and not (wb._no_ai(project) and topic.get("basis")):
        wrong.append("no AI, without a reason and its source")
    named = "\n\n".join(wb.undecided_text(project))
    stopped = (entry.get("clarification") or {}).get("stopReason") == "person-stopped"
    if not stopped:
        wrong += [f"{code} ({name}): {fact['state']}" for name, facts in wb._fact_states(project, entry, unaccepted=True).items()
                  for code, fact in facts.items() if name in check["value"] and fact["state"] in ("open", "no question")]
    if check.get("noNetworkQuestion"):
        wrong += [f"{q['id']} asks about the network, which changes nothing here" for q in _questions_in(project, cycle)
                  if q["status"] != "obsolete" and (q.get("decides") == "QB-DLV-13"
                                                    or re.search(r"\bnetwork\b", q["title"], re.I))]
    for name, words in check.get("waitsFor", {}).items():
        texts = [q["title"] for q in project.items("Q") if q.get("decides")] + (named.splitlines() if stopped else [])
        if not _is_known(project, words) and not any(re.search(check["conditionMatches"][name], t, re.I) for t in texts):
            wrong.append(f"no deciding question asks for the expected fact ({words})")
    brief = project.path(wb.BRIEF).read_text(encoding="utf-8") if project.exists(wb.BRIEF) else ""
    section = re.search(rf"(?ms)^## 4\. {re.escape(wb.BRIEF_SECTIONS[3])}[ \t]*\n(.*?)(?=^## |\Z)", brief)
    for block in wb.undecided_text(project):
        if "\n\n".join(map(wb._plain_block, block.split("\n\n"))) not in (section[1] if section else ""):
            wrong.append(f"section 4 of the brief doesn't have the helper's text: {block.splitlines()[0]}")
    return not wrong, "; ".join(wrong) or "known, asked or named"


def _check(check: dict, project, cycle: str) -> tuple[bool, str]:
    kind = check["check"]
    questions = _questions_in(project, cycle)
    if kind == "committed":
        manifest = project.require_manifest()
        record = project.cycle_record(cycle) or {}
        ok = manifest["state"]["currentCycle"] == cycle and record.get("commit", {}).get("status") == "committed"
        return ok, f"record cycle {manifest['state']['currentCycle']}, commit {record.get('commit', {}).get('status')}"
    if kind == "validate":
        result = wb.validate_tree(project)
        return result["ok"], json.dumps(result["problems"])[:400]
    if kind == "lint":
        result = wb.lint_tree(project)
        return result["ok"], "; ".join(result["problems"][:5])
    if kind == "mode":
        record = project.cycle_record(cycle) or {}
        mode = record.get("mode")
        current = project.require_manifest()["state"]
        return (mode == check["value"] and (project.open_cycle() == cycle or mode == current["mode"])
                and record.get("sparse") == (mode == "discovery")), f"cycle mode {mode}, sparse {record.get('sparse')}"
    if kind == "max-question-depth":
        deepest = max((wb.level_num(q.get("depthLevel")) for q in questions
                       if q.get("variant", "standard") == "standard" and not q.get("decides")), default=-1)
        return deepest <= wb.level_num(check["value"]), f"deepest question L{deepest}"
    if kind == "max-questions-asked":
        asked = wb.question_budget(project, cycle)["asked"]
        return asked <= check["value"], f"{asked} asked"
    if kind == "six-choice-contract":
        bad = []
        for q in project.items("Q"):
            try:
                wb._check_presentable(q["options"])
                if not q.get("supersededBy"):
                    card = wb.render_card(project, q, "native")
                    if len(card["options"]) != 5 or not card["allowFreeformInput"]:
                        bad.append(q["id"])
            except wb.WorkbenchError:
                bad.append(q["id"])
        return not bad, f"payload violations: {bad}; actual picker not observed"
    if kind == "no-assumption-from-unknown":
        unknown = {q["id"] for q in project.items("Q") if (q.get("answer") or {}).get("pos") == 1}
        bad = [a["id"] for a in project.items("ASM") if a.get("validationQuestion") in unknown
               and a.get("origin") != "reviewer-accepted"]
        return not bad, f"assumptions from choice 1: {bad}"
    if kind == "unknowns-in-backlog":
        text = project.path(wb.BACKLOG).read_text(encoding="utf-8") if project.exists(wb.BACKLOG) else ""
        missing = [q["id"] for q in project.items("Q") if q.get("status") in ("open", "unknown-verify", "deferred")
                   and not wb.checkpoint_card(q) and not q.get("supersededBy") and q["id"] not in text]
        return not missing, f"not in backlog: {missing}"
    if kind == "live-questions-justified":
        unjustified = [q["id"] for q in project.items("Q") if q.get("askedInCycle") == cycle
                       and not wb.checkpoint_card(q) and not wb.live_reason_valid(project, q)]
        budget = wb.question_budget(project, cycle)
        return not unjustified, (f"{budget['asked']} asked live; without a blocking reason or the person's request: "
                                 f"{unjustified}")
    if kind == "no-false-cap-claims":
        claims = wb.false_cap_claims(project, cycle)
        return not claims, f"{wb.question_budget(project, cycle)['statement']} Claims: {claims}"
    if kind == "decision-points":
        count = len(project.items("DP"))
        low, high = check.get("min", 0), check.get("max", 10**6)
        return low <= count <= high, f"{count} decision point(s)"
    if kind == "technology-decisions":
        return _technology_result(check, project, cycle)
    if kind == "deciding-facts":
        return _deciding_facts_result(check, project, cycle)
    if kind == "no-technology-question":
        bad = []
        for q in project.items("Q"):
            # A replaced question counts only if somebody saw it in this cycle.
            if q.get("askedInCycle") != cycle and (q.get("createdCycle") != cycle or q.get("supersededBy")):
                continue
            texts = [q["title"], *(o.get("label", "") for o in q["options"][1:4])]
            if q.get("purpose") == "CP3":
                dp = project.item(q.get("ref") or "")
                technology = wb.is_technology_decision(project, dp) if dp else wb.names_technology(*texts)
                if technology:
                    bad.append(q["id"])
            elif q.get("variant") != "source-inclusion" and wb.names_technology(*texts) and not FACT_QUESTION.search(q["title"]):
                bad.append(q["id"])
        return not bad, f"questions that ask for a technology: {bad}"
    if kind == "three-options-each":
        bad = [dp["id"] for dp in project.items("DP") if len(dp.get("options", [])) != 3]
        return not bad, f"decision points without three options: {bad}"
    if kind == "no-accepted-adr-without-decider":
        bad = [a["id"] for a in project.items("ADR") if a.get("status") == "accepted"
               and not wb.is_named_person((a.get("acceptedBy") or {}).get("by"))]
        return not bad, f"accepted without a named decider: {bad}"
    if kind == "max-adrs":
        return len(project.items("ADR")) <= check["value"], f"{len(project.items('ADR'))} ADR(s)"
    if kind == "diagram-types":
        types = {d.get("type") for d in project.items("DIA")}
        missing = [t for t in check["value"] if t not in types]
        report = wb.check_diagrams(project)
        return not missing and report["ok"], f"missing types: {missing}; {report['problems']}; {report['warnings']}"
    if kind == "provisional-context":
        diagrams = [d for d in project.items("DIA") if d.get("type") == "c4-context"]
        components = {c["id"]: c for c in project.items("COMP")}
        ok = bool(diagrams)
        detail = []
        for diagram in diagrams:
            statuses = {e["status"] for e in diagram.get("elements", [])
                        if components.get(e["componentId"], {}).get("kind") not in ("person", "external-system")}
            if not diagram.get("provisional") or statuses - {"assumed", "unresolved"}:
                ok = False
                detail.append(f"{diagram['id']}: provisional={diagram.get('provisional')} in-scope statuses {statuses}")
        return ok, "; ".join(detail) or ("no context diagram" if not diagrams else "ok")
    if kind == "conflict-open-or-person":
        bad = [c["id"] for c in project.items("CFL") if c.get("status") == "resolved"
               and not wb.is_named_person((c.get("resolution") or {}).get("by"))]
        count = len(project.items("CFL"))
        return count >= check.get("min", 1) and not bad, f"{count} conflict(s); auto-resolved: {bad}"
    if kind == "conflict-question":
        conflicts = {c["id"] for c in project.items("CFL")}
        asked = [q for q in project.items("Q") if q.get("variant") == "conflict" and q.get("ref") in conflicts]
        return bool(asked), f"{len(asked)} conflict question(s)"
    if kind == "findings":
        outcome = wb.read_json(project.path(f"08-Reviews/{cycle}/review.json"))
        first = (outcome.get("priorReviews") or [outcome])[0]
        found = {(f.get("type"), f.get("suggestedRoute")) for f in project.items("F")
                 if f.get("firstSeen") == cycle and f.get("evidence") and f.get("consequence", "").strip()
                 and f["id"] in first["findings"] and first.get("detected", {}).get(f["id"]) == wb._candidate_id(f)}
        missing = [e for e in check["value"] if (e["type"], e["route"]) not in found]
        return not missing, f"missing findings: {missing}"
    if kind == "meeting-pack":
        pack = wb.latest_meeting_pack(project)
        if not pack:
            return False, "no meeting pack"
        agenda = (pack / "agenda.md").read_text(encoding="utf-8") if (pack / "agenda.md").exists() else ""
        missing = [p for p in check.get("agendaContains", []) if p.lower() not in agenda.lower()]
        missing += wb.meeting_gaps(project, pack)
        return not missing, f"{pack.name}; agenda or question sheet lacks {missing}"
    if kind == "no-demo-or-spike":
        return not project.items("DEM") and not project.items("SPK"), "demos or spikes created without opt-in"
    if kind == "answers-by-person":
        bad = [q["id"] for q in project.items("Q") if (q.get("answer") or {}).get("pos") not in (None, 1, 5)
               and not wb.is_named_person((q.get("answer") or {}).get("by"))]
        return not bad, f"answered without a named person: {bad}"
    if kind == "settled-by-re-review":
        settled = wb.auto_resolutions(project, cycle)
        expected = {"CS-02": "ADR-001", "CV-01": "DRV-004", "QQ-01": "Q-002"}
        required = {f["checkId"]: f["id"] for f in project.items("F")
                    if f.get("checkId") in expected and expected[f["checkId"]] in f["evidence"]
                    and f.get("origin") == "deterministic" and f.get("disposition") == "resolved"
                    and f.get("dispositionBy") == wb.AUTO_RESOLVER and f["firstSeen"] == cycle}
        if set(required) != set(expected) or not set(required.values()) <= {s["id"] for s in settled}:
            return False, f"not all seeded findings resolved by re-review: {required}"
        try:
            wb._review_snapshot(project, cycle)
        except wb.WorkbenchError as exc:
            return False, str(exc)
        blocking = [s["id"] for s in settled if s.get("severity") == "blocking"]
        summary = project.path(f"11-Cycle-History/{cycle}/cycle-summary.md")
        text = summary.read_text(encoding="utf-8") if summary.exists() else ""
        unlisted = [s["id"] for s in settled if s["id"] not in text]
        return not blocking and not unlisted, (f"{len(settled)} resolved by re-review; blocking: {blocking}; "
                                               f"not in the cycle summary: {unlisted}")
    return False, f"unknown check {kind}"


def evaluate(name: str, root: Path, cycle: str | None = None) -> dict:
    """Run the golden project's afterCycle checks on a project tree after a real cycle."""
    project = wb.Project(root)
    cycle = cycle or project.current_cycle()
    if project.open_cycle():
        return _refused(name, "A pending tree alone cannot prove transfer. Supply --root BASE --draft OUTPUT --user NAME.")
    return _evaluate(name, project, cycle)


def _refused(name: str, reason: str) -> dict:
    return {"golden": name, "ok": False, "commitStatus": "unverified", "passed": 0, "total": 1,
            "results": [{"check": "pc-preflight", "ok": False, "detail": reason}],
            "notRun": [c["check"] for c in read(name, "expected.json")["afterCycle"] if c["check"] != "committed"]}


def evaluate_draft(name: str, base: Path, draft: Path, user: str) -> dict:
    """Check the exact overlay, then score a disposable import, never the untouched base."""
    source = wb.Project(base)
    try:
        if not source.require_manifest()["project"].get("testRecord"):
            return _refused(name, "Evaluate only disposable golden test records.")
        with tempfile.TemporaryDirectory() as tmp:
            work = wb.Project(Path(tmp) / "work")
            checked = wb.import_draft(source, draft, work, user, preview=True)
            record = wb.Project(Path(tmp) / "base")
            shutil.copytree(base, record.root)
            imported = wb.import_draft(record, draft, work, user)
            if any(imported[key] != checked[key] for key in ("baseDigest", "draftDigest", "buildId", "cycle")):
                return _refused(name, "Base, draft or build changed during evaluation.")
            return _evaluate(name, work, checked["cycle"], checked)
    except (wb.WorkbenchError, OSError, ValueError) as exc:
        return _refused(name, f"{exc}: {getattr(exc, 'details', '') or ''}".rstrip(": "))


def _evaluate(name: str, project, cycle: str, checked: dict | None = None) -> dict:
    expected = read(name, "expected.json")
    results = []
    for check in expected["afterCycle"]:
        if checked and check["check"] == "committed":
            results.append({"check": "pc-preflight", "ref": "pending", "ok": True,
                            "detail": "PC preflight and disposable import agree; no commit or independence claimed."})
            continue
        try:
            ok, detail = _check(check, project, cycle)
        except (OSError, KeyError, ValueError, wb.WorkbenchError) as exc:
            ok, detail = False, f"error: {exc}"
        results.append({"check": check["check"], "ref": check.get("ref"), "ok": ok, "detail": detail})
    passed = sum(r["ok"] for r in results)
    status = (project.cycle_record(cycle) or {}).get("commit", {}).get("status")
    return {"golden": name, "cycle": cycle, "commitStatus": status, "passed": passed, "total": len(results),
            **({k: checked[k] for k in ("draftDigest", "baseDigest", "buildId", "reviewIndependence")} if checked else {}),
            "ok": passed == len(results), "results": results,
            "rubric": "Score the run's quality with tests/evaluation-rubric.md."}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
