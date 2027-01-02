"""Shared helpers for the workbench tests (stdlib only)."""

from __future__ import annotations

import errno
import importlib.util
import json
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import golden

wb = golden.wb
TOOLS = golden.WORKBENCH_ROOT / "tools"


def load_tool(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def forward(*labels: str) -> list[dict]:
    return [{"label": label, "pros": ["pro"], "cons": ["con"], "consequence": "consequence"} for label in labels]


def _flow_label(flow, step):
    return (f"{flow['id']}:{step['n']} {step['interaction']} | {step['protocol']} | {step['auth']}"
            + (" | Human approval" if step.get("humanApproval") else ""))


def _drawio(title, nodes, flow, security):
    document = ET.Element("mxfile", host="drawio")
    page = ET.SubElement(document, "diagram", name=title)
    root = ET.SubElement(ET.SubElement(page, "mxGraphModel", pageWidth="1920", pageHeight="1080"), "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(key, value, x, y, width, height, parent="1", style=""):
        cell = ET.SubElement(root, "mxCell", id=key, value=value, parent=parent, vertex="1",
                             style=style + "whiteSpace=wrap;")
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(width), height=str(height),
                      attrib={"as": "geometry"})

    vertex("title", title, 10, 10, 900, 40)
    vertex("legend", "Legend: confirmed / proposed / external / unresolved", 10, 1000, 900, 40)
    lanes = (["Trust boundary: channel", "Trust boundary: service"] if security else
             ["Users & channels", "Experience", "Orchestration", "Tools", "Applications", "Data", "Foundation"])
    for i, name in enumerate(lanes):
        vertex(f"lane{i}", name, 15 + 265*i, 70, 250, 900, style="swimlane;dashed=1;" if security else "swimlane;")
    for i, (alias, item) in enumerate(nodes.items()):
        lane = int(i >= 2) if security else {"users-and-channels": 0, "experience": 1, "orchestration": 2,
                                              "applications-and-apis": 4}.get(item.get("layer"), i)
        label = f"{item.get('product') or item['name']} [{item['id']}] {item['status']}"
        vertex(alias, label, 10, 45 + i*245, 225, 80, f"lane{lane}", "rounded=1;")
    aliases = {c["id"]: key for key, c in nodes.items()}
    arrows = {}
    for step in flow["steps"]:
        arrows.setdefault(frozenset((step["from"], step["to"])), []).append(step)
    for i, steps in enumerate(arrows.values(), 1):
        ends = [(step["from"], step["to"]) for step in steps]
        edge = ET.SubElement(root, "mxCell", id=f"edge-{i}", parent="1", edge="1",
                             value=" · ".join(f"{int(flow['id'][4:])}.{step['n']}"
                                              + (" approval" if step.get("humanApproval") else "") for step in steps),
                             source=aliases[ends[0][0]], target=aliases[ends[0][1]],
                             style="endArrow=block;html=1;labelBackgroundColor=#ffffff;"
                             + ("startArrow=block;" if len(set(ends)) > 1 else "")
                             + ("" if any(step["sync"] for step in steps) else "dashed=1;"))
        ET.SubElement(edge, "mxGeometry", relative="1", attrib={"as": "geometry"})
    return ET.tostring(document, encoding="unicode")


def supply_views(work):
    """Synthetic visualization stage for the helper tests, never run by a validator."""
    maturity = wb.compute_maturity(work)["maturity"]
    rich = maturity >= "M2"
    cycle = work.current_cycle()
    existing = {d["type"] for d in work.items("DIA")}

    def component(name, kind, status, layer=None):
        return wb.add_item_with_rules(work, "COMP", {"name": name, "kind": kind, "status": status, "layer": layer,
            "drivers": [d["id"] for d in work.items("DRV")] if kind == "container" else []})["id"]

    def view(kind, refs, flow=None):
        if kind in existing:
            return
        identifier = wb.next_id(work, "DIA")
        title = f"{identifier} {cycle} {kind}"
        nodes = {f"n{i}": work.item(ref) for i, ref in enumerate(refs, 1)}
        aliases = {v["id"]: k for k, v in nodes.items()}
        mapping = " · ".join(f"{k} = {v['id']}" for k, v in nodes.items())
        lines = [f"%% {title}", f"%% component map: {mapping}"]
        xml = kind in ("ms-solution", "security-dataflow")
        if xml:
            text = _drawio(title, nodes, flow, kind == "security-dataflow")
        elif kind == "sequence":
            lines += ["sequenceDiagram", "    autonumber"]
            lines += [f"    participant {key} as {c['name']}" for key, c in nodes.items()]
            lines.append("    Note over n1,n2: Legend: solid synchronous, dashed asynchronous")
            for step in flow["steps"]:
                arrow = "->>" if step["sync"] else "-->>"
                lines.append(f"    {aliases[step['from']]}{arrow}{aliases[step['to']]}: {_flow_label(flow, step)}")
            text = "\n".join(lines)
        else:
            lines.append("flowchart LR")
            lines += [f'    {key}["{c["name"]}<br/>{c["status"]}"]:::{c["status"]}' for key, c in nodes.items()]
            if flow:
                lines += [f'    {aliases[s["from"]]} -- "{s["interaction"]}" --> {aliases[s["to"]]}'
                          for s in flow["steps"]]
            else:
                lines.append('    n1 -- "Requests assistance" --> n2')
            lines += ["    subgraph Legend", '    lg["Status shown on each element"]', "    end"]
            text = "\n".join(lines)
        rel = f"04-Diagrams/src/{identifier}-{kind}.{'drawio' if xml else 'mmd'}"
        wb.write_text(work.path(rel), text + "\n")
        wb.add_item_with_rules(work, "DIA", {"id": identifier, "type": kind, "title": kind,
            "source": rel, "cycle": cycle, "provisional": not rich, "renderStatus": "source-only",
            "elements": [{"componentId": c["id"], "status": c["status"]} for c in nodes.values()],
            "flows": [flow["id"]] if flow else []})

    if "c4-context" not in existing:
        person = component("Requester", "person", "confirmed", "users-and-channels")
        system = component("Request service", "software-system", "proposed" if rich else "unresolved")
        view("c4-context", [person, system])
    if not rich:
        return
    if not work.items("FLW"):
        channel = component("Service channel", "channel", "proposed", "users-and-channels")
        operator = component("Approver", "person", "confirmed", "users-and-channels")
        runtime = component("Processing API", "container", "proposed", "experience")
        external = component("Record service", "external-system", "external", "applications-and-apis")
        steps = [(channel, operator, "Request confirmation"), (operator, channel, "Confirm request"),
                 (channel, runtime, "Forward confirmation"), (runtime, external, "Submit approved update")]
        wb.add_item_with_rules(work, "FLW", {"name": "Confirmed update", "requiresHumanApproval": True, "steps": [
            {"n": n, "from": a, "to": b, "interaction": label, "humanApproval": n == 2,
             "sync": True, "protocol": "HTTPS", "auth": "user-delegated"}
            for n, (a, b, label) in enumerate(steps, 1)]})
    flow = work.items("FLW")[0]
    refs = list(dict.fromkeys(step[k] for step in flow["steps"] for k in ("from", "to")))
    for kind in ("c4-container", "ms-solution", "sequence", "security-dataflow"):
        view(kind, refs, flow)
    if maturity >= "M3":
        view("deployment", refs, flow)


def read_all(work):
    """Record that every text that still counts is right."""
    wb.reading(work, {"right": list(wb.reading(work)["read"])})


def deliver_review(work, scope="full", resolved=None, rechecked=None, *, prepare=True):
    if work.open_cycle() and wb._needs_round(work, wb.question_budget(work)):
        wb.stop_clarification(work, "person-stopped", "Vera Lang")
    if prepare:
        supply_views(work)
        wb.render_handoff(work)
    wb.record_checks(work, wb.deterministic_checks(work))
    read_all(work)
    result = wb.write_review(work, scope, None, wb.VERSION, resolved, rechecked=rechecked)
    cycle = work.current_cycle()
    root = f"08-Reviews/{cycle}"
    # The shipped template must satisfy the helper's check of the report.
    template = golden.WORKBENCH_ROOT / "skills/arch-review/templates/review-report.template.md"
    report = f"# Review {cycle}\n" + next(line for line in template.read_text("utf-8").splitlines() if "{n}" in line)
    for field, value in (("n", result["iteration"]), ("limit", result["limit"]), ("outcome", result["outcome"])):
        report = report.replace("{%s}" % field, str(value))
    report += "\n"
    report += "\n".join(result["findings"] + result["noLongerDetected"] + result.get("rechecked", []))
    wb.write_text(work.path(f"{root}/review-report.md"), report)
    envelope = {"skill": "arch-review", "version": wb.VERSION, "cycle": cycle, "status": "ok",
                "summary": result["outcome"], "routes": result["routes"], "userPrompts": [], "errors": [],
                "stateChanges": [], "writes": [{"path": f"{root}/{name}", "op": "update"}
                                             for name in ("review.json", "review-report.md")]}
    wb.record_envelope(work, envelope, wb.check_envelope(work, envelope))
    if prepare:
        wb.render_handoff(work)
    return result


def review_and_pack(work, record=None):
    """Supply the normal preconditions for the low-level commit tests. `record` carries its mapping evidence."""
    pack = wb.meeting_pack(work)
    wb.write_text(pack / "agenda.md", "# Agenda\nReview scope\n")
    wb.write_text(pack / "question-sheet.md", "\n".join(q["id"] for q in work.items("Q")))
    wb.write_text(pack / "slide-outline.md", "# Design\n")
    deliver_review(work)
    if work.exists(wb.WORK_MARKER):
        wb.summarize_cycle(record or wb.Project(wb.read_json(work.root / wb.WORK_MARKER)["record"]), work)


def seal(draft):
    """Bind a copied or changed draft as `cycle handoff` does, so that a test reaches the checks behind it."""
    project = wb.Project(Path(draft))
    cycle = project.open_cycle()
    for path in [p for p in project.root.rglob("*") if p.is_file()]:
        rel = path.relative_to(project.root).as_posix()
        if (rel in (*wb.DRAFT_SKIP, wb.TRANSFER_LIST, wb.WORK_MARKER)
                or rel.startswith("11-Cycle-History/") and not rel.startswith(f"11-Cycle-History/{cycle}/")):
            path.unlink()
    entry = project.cycle_record(cycle)
    entry["handoffDigest"] = wb._handoff_digest(entry, {
        p.relative_to(project.root).as_posix(): wb._shared_digest(p) for p in project.root.rglob("*") if p.is_file()})
    project.save_cycle_record(entry)
    return draft


def disposition_card(work, fid, by, choice, *, source="human", text=None):
    """Simulate a prompted CP6 response in a disposable test record."""
    qid = wb.add_item_with_rules(work, "Q", {"variant": "finding-disposition", "ref": fid,
                                 "title": f"How should we handle {fid}?", "whyItMatters": "Resolve the blocker."})["id"]
    wb.mark_asked(work, qid)
    wb.apply_answer(work, qid, choice, text, by, "direct" if text else None, response_source=source)
    return work.item(qid)


@contextmanager
def refused_renames(folder: Path, refusals: int | None = None, error: OSError | None = None, *,
                    to: Path | None = None, unless: str = ""):
    """Refuse to rename directories below one folder, as some Cowork session folders do. `to` refuses only
    that target, and `unless` allows sources whose name starts with it."""
    rename, left = Path.rename, [refusals]

    def refuse(path, target):
        chosen = (to is None or Path(target) == to) and not (unless and path.name.startswith(unless))
        if chosen and path.is_dir() and path.resolve().is_relative_to(folder.resolve()) and left[0] != 0:
            if left[0] is not None:
                left[0] -= 1
            raise error or OSError(errno.EIO, "Input/output error", str(path), None, str(target))
        return rename(path, target)

    with patch.object(Path, "rename", refuse):
        yield


def tree(folder: Path) -> dict[str, bytes | None]:
    """Every file with its content and every folder, to prove that nothing changed."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() if p.is_file() else None for p in folder.rglob("*")}


class ProjectCase(unittest.TestCase):
    """A fresh copy of a golden project in a temporary folder for each test."""

    def accepts_too_early(self, project, adr, by, waits_for):
        """The yes is kept, and the record stays proposed (#688)."""
        result = wb.accept_adr(project, adr, by)
        self.assertFalse(result["accepted"])
        self.assertEqual(project.item(adr)["status"], "proposed")
        self.assertRegex(result["message"], waits_for)

    golden_name = "sparse-first-call"
    stage = "seeded"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.root = golden.build(self.golden_name, self.tmp, self.stage)
        self.project = wb.Project(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def reload(self):
        self.project = wb.Project(self.root)
        return self.project

    def add_question(self, topic="TOP-business", level="L0", labels=("A", "B", "C"), **extra) -> str:
        item = {"topic": topic, "depthLevel": level, "title": f"{topic} {level} question?", "whyItMatters": "Test.",
                "forward": forward(*labels), "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"}}
        item.update(extra)
        return wb.add_item_with_rules(self.project, "Q", item)["id"]

    def cli(self, *argv: str) -> tuple[int, object]:
        from contextlib import redirect_stderr, redirect_stdout
        from io import StringIO
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = wb.main(list(argv))
        text = out.getvalue() or err.getvalue()
        try:
            return code, json.loads(text)
        except json.JSONDecodeError:
            return code, text

    def start_cycle(self, user="Vera Lang") -> wb.Project:
        work = wb.Project(self.tmp / "work")
        wb.start_cycle(self.project, work, user, "test", False, False, False)
        return wb.Project(self.tmp / "work")

    def copy_tree(self, name: str) -> Path:
        target = self.tmp / name
        shutil.copytree(self.root, target)
        return target
