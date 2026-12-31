#!/usr/bin/env python3
"""Build Cowork upload packages for the arch-* skills and check Cowork's limits (stdlib only).

Usage:
  package-skills.py [--out DIR] [--layout multi|single|both] [--check-only]

Layouts:
  multi   One folder and one .zip per skill (SKILL.md at the zip root), plus
          arch-workbench-skills-<version>.zip for transport only. Upload
          the individual zips in Cowork (Plugins > Add > Upload), or copy the folders to
          OneDrive /Documents/Cowork/skills/. This is the default design.
  single  One skill, arch-workbench, whose SKILL.md is the orchestrator and
          whose references/ hold one file per sub-skill. This is the fallback
          for platform assumptions A1 and A2 (no skill composition): the
          orchestrator reads the sub-skill instructions as reference files.

Every skill gets scripts/workbench.py and scripts/schemas.bundle.json (all
schemas in one file), so it stays within the companion-file limit.

Checks (strictest documented Cowork limits, see docs/platform-verification.md):
name 1-64 characters, kebab-case, equal to the folder name, not a built-in
skill name; description 1-1024 characters; metadata.version semver;
SKILL.md at most 20,000 characters; at most 20 companion files, also in both
generated layouts; at most 5 MB
per file and 10 MB per skill; no hidden files; safe file names; every
supporting file the SKILL.md names exists; no dependency on Copilot Chat
(CT-14).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("workbench", HERE / "workbench.py")
wb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wb)
WORKBENCH_ROOT = HERE.parent
SKILLS_DIR = WORKBENCH_ROOT / "skills"
SCHEMAS_DIR = WORKBENCH_ROOT / "schemas"
SHARED_DIR = WORKBENCH_ROOT / "skills" / "_shared"
SHARED_FILES = ("interaction-standard.md",)

MAX_SKILL_MD_CHARS = 20_000
MAX_COMPANIONS = 20
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_SKILL_BYTES = 10 * 1024 * 1024
MAX_DESCRIPTION = 1024
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9 _.!-]+$")
WINDOWS_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
BUILT_IN_NAMES = {"word", "excel", "powerpoint", "pdf", "email", "meetings", "enterprise-search", "deep-research",
                  "adaptive-cards", "app", "daily-briefing"}
FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
FILE_REF_RE = re.compile(r"`((?:templates/|question-bank/)?[a-z0-9][a-z0-9.-]*\.(?:md|json|mmd|drawio))`")
CHAT_DEPENDENCY_RE = re.compile(r"copilot chat", re.IGNORECASE)
CHAT_ALLOWED_RE = re.compile(r"\b(not|never|no|without|isn't|doesn't|don't|unavailable)\b", re.IGNORECASE)


def front_matter(text: str) -> dict:
    """The flat keys and the metadata map of a SKILL.md front matter."""
    match = FRONT_RE.match(text)
    if not match:
        return {}
    data: dict = {}
    section = None
    key = None
    for line in match.group(1).splitlines():
        if not line.strip():
            continue
        if line.startswith("  ") and section:
            sub = re.match(r"^\s+([A-Za-z_-]+):\s*(.*)$", line)
            if sub:
                data.setdefault(section, {})[sub.group(1)] = sub.group(2).strip().strip("'\"")
            continue
        if line.startswith("  ") and key:
            data[key] += " " + line.strip()
            continue
        top = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if top:
            key = top.group(1)
            value = top.group(2).strip()
            if value == "":
                section = key
                data[key] = {}
            else:
                section = None
                data[key] = value.strip("'\"")
    return data


def skill_folders() -> list[Path]:
    return sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").exists())


def yaml_problems(text: str) -> list[str]:
    """Front matter lines a strict YAML parser rejects or misreads. Copilot CLI and
    VS Code parse the front matter as YAML; a plain scalar can't contain ': ' or
    ' #', or start with an indicator character, without quotes."""
    match = FRONT_RE.match(text)
    if not match:
        return ["no YAML front matter"]
    problems = []
    for number, line in enumerate(match.group(1).splitlines(), start=2):
        item = re.match(r"^(\s*)([A-Za-z_-]+):(\s+)(.*)$", line)
        if not item or not item.group(4):
            continue
        value = item.group(4)
        if value[0] in "\"'":
            continue
        if ": " in value or value.endswith(":") or " #" in value or value[0] in "[]{}&*!|>%@`,?-":
            problems.append(f"front matter line {number}: quote the value of `{item.group(2)}` "
                            "(it contains ': ', ' #', or starts with a YAML indicator)")
    return problems


def check_skill(folder: Path) -> list[str]:
    """Problems that would stop the skill from loading in Cowork, Copilot CLI, or VS Code."""
    problems = []
    skill_md = folder / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    problems += yaml_problems(text)
    for shared in SHARED_FILES:
        if shared not in text:
            problems.append(f"SKILL.md doesn't point to {shared} (packaged into every skill)")
    meta = front_matter(text)
    name = meta.get("name", "")
    if not (1 <= len(name) <= 64 and NAME_RE.match(name)):
        problems.append(f"name {name!r} must be 1-64 lowercase letters, digits, and hyphens")
    if name != folder.name:
        problems.append(f"name {name!r} must equal the folder name {folder.name!r}")
    if name in BUILT_IN_NAMES:
        problems.append(f"name {name!r} collides with a built-in Cowork skill")
    description = meta.get("description", "")
    if not (1 <= len(description) <= MAX_DESCRIPTION):
        problems.append(f"description has {len(description)} characters (1-{MAX_DESCRIPTION})")
    version = (meta.get("metadata") or {}).get("version", "") if isinstance(meta.get("metadata"), dict) else ""
    if not re.match(r"^\d+\.\d+\.\d+$", version):
        problems.append("metadata.version must be MAJOR.MINOR.PATCH")
    elif version != wb.VERSION:
        problems.append(f"metadata.version must match the helper ({wb.VERSION})")
    if any(v != version for v in re.findall(r'"version"\s*:\s*"(\d+\.\d+\.\d+)"', text)):
        problems.append("sample result envelope version must match metadata.version")
    if len(text) > MAX_SKILL_MD_CHARS:
        problems.append(f"SKILL.md has {len(text)} characters (max {MAX_SKILL_MD_CHARS})")
    files = [p for p in folder.rglob("*") if p.is_file()]
    companions = [p for p in files if p != skill_md]
    bundled = 2 + len(list(SHARED_DIR.glob("*.md")))
    if len(companions) + bundled > MAX_COMPANIONS:
        problems.append(f"{len(companions)} companion files + {bundled} bundled exceed {MAX_COMPANIONS}")
    total = 0
    for path in files:
        rel = path.relative_to(folder)
        size = path.stat().st_size
        total += size
        if size > MAX_FILE_BYTES:
            problems.append(f"{rel.as_posix()} is larger than 5 MB")
        for part in rel.parts:
            if part.startswith("."):
                problems.append(f"{rel.as_posix()}: hidden files aren't allowed")
            if not SAFE_NAME_RE.match(part) or part.split(".")[0].lower() in WINDOWS_RESERVED:
                problems.append(f"{rel.as_posix()}: unsafe file name")
    if total > MAX_SKILL_BYTES:
        problems.append(f"skill is {total} bytes (max 10 MB)")
    for ref in set(FILE_REF_RE.findall(text)):
        if ref.split("/")[0] in ("templates", "question-bank") and not (folder / ref).exists():
            problems.append(f"SKILL.md names {ref}, which isn't in the skill folder")
    for line in text.splitlines():
        if CHAT_DEPENDENCY_RE.search(line) and not CHAT_ALLOWED_RE.search(line):
            problems.append(f"possible dependency on Copilot Chat (CT-14): {line.strip()[:100]}")
    return problems


def check_all() -> dict[str, list[str]]:
    results = {folder.name: check_skill(folder) for folder in skill_folders()}
    expected = set(wb.SKILLS)
    mismatch = expected.symmetric_difference(results)
    if mismatch:
        results["(catalog)"] = [f"missing or unexpected skills: {', '.join(sorted(mismatch))}"]
    return {k: v for k, v in results.items() if v}


def schema_bundle(target: Path) -> str:
    bundle = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SCHEMAS_DIR.glob("*.schema.json"))}
    bundle["common.schema.json"]["x-workbench-build"] = {
        **wb.build_info(), "files": wb.package_files(target), "schemaDigest": wb._fingerprint(bundle)}
    return json.dumps(bundle, indent=1, ensure_ascii=False) + "\n"


def _bank_files() -> list[Path]:
    """The single-skill layout is at the file limit, so these shared files become part of the question bank."""
    return [p for p in sorted(SHARED_DIR.glob("*.md")) if p.name not in SHARED_FILES]


def _point_to_bank(folder: Path) -> None:
    bank = "references/arch-clarify-question-bank.md"
    for path in folder.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        for name in (p.name for p in _bank_files()):
            text = re.sub(rf"(?<!<!-- ){re.escape(name)}", bank, text)
        path.write_text(text, encoding="utf-8", newline="\n")


def add_scripts(target: Path, shared_files: list[Path] | None = None) -> None:
    scripts = target / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HERE / "workbench.py", scripts / "workbench.py")
    for shared in sorted(SHARED_DIR.glob("*.md")) if shared_files is None else shared_files:
        (target / shared.name).write_text(shared.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    if shared_files is not None:
        _point_to_bank(target)  # before the bundle, which holds a checksum of every file
    (scripts / "schemas.bundle.json").write_text(schema_bundle(target), encoding="utf-8", newline="\n")


def workbench_version() -> str:
    meta = front_matter((SKILLS_DIR / "arch-orchestrator" / "SKILL.md").read_text(encoding="utf-8"))
    return (meta.get("metadata") or {}).get("version", "0.0.0")


def zip_folder(folder: Path, target: Path, prefix: str = "") -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                info = zipfile.ZipInfo((Path(prefix) / path.relative_to(folder)).as_posix())
                archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


def build_multi(out: Path) -> list[Path]:
    root = out / "multi"
    root.mkdir(parents=True, exist_ok=True)
    built = []
    for folder in skill_folders():
        target = root / folder.name
        shutil.copytree(folder, target)
        if folder.name == "arch-visualize":
            shutil.copytree(HERE / "vendor", target / "scripts")
        add_scripts(target)
        zip_folder(target, root / f"{folder.name}.zip")
        built.append(root / f"{folder.name}.zip")
    combined = out / f"arch-workbench-skills-{workbench_version()}.zip"
    with zipfile.ZipFile(combined, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder in sorted(p for p in root.iterdir() if p.is_dir()):
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    archive.writestr(zipfile.ZipInfo(path.relative_to(root).as_posix()), path.read_bytes(),
                                     compress_type=zipfile.ZIP_DEFLATED)
    built.append(combined)
    return built


def _body(text: str) -> str:
    match = FRONT_RE.match(text)
    return text[match.end():] if match else text


def _fence(path: Path) -> str:
    language = {".json": "json", ".mmd": "mermaid", ".drawio": "xml"}.get(path.suffix, "markdown")
    content = path.read_text(encoding="utf-8").rstrip("\n")
    fence = "````" if "```" in content else "```"
    return f"{fence}{language}\n{content}\n{fence}"


def build_single(out: Path) -> Path:
    """The A1/A2 fallback: one skill with the sub-skills as reference files."""
    target = out / "single" / "arch-workbench"
    references = target / "references"
    references.mkdir(parents=True, exist_ok=True)
    orchestrator = SKILLS_DIR / "arch-orchestrator"
    text = (orchestrator / "SKILL.md").read_text(encoding="utf-8")
    meta = front_matter(text)
    version = (meta.get("metadata") or {}).get("version", "0.0.0")
    header = ("---\nname: arch-workbench\n"
              "description: Runs the architecture design process for a customer project in Cowork (single-skill "
              "package). Use when the user wants to start, continue, review, or prepare the next meeting for an "
              "architecture design. Covers onboarding, context, discovery, public technical research, clarification, options, visualization, "
              "ADRs, spikes, review, demos, and meeting packs.\n"
              "compatibility: Microsoft 365 Copilot Cowork, GitHub Copilot CLI, or VS Code. Fallback package for "
              "platforms without skill composition (assumptions A1, A2).\n"
              f"metadata:\n  author: PerfectThymeTech/agentic-engineering\n  source: cowork/architecture-workbench\n"
              f"  version: {version}\n---\n\n")
    note = ("> **Single-skill package.** To run a sub-skill, read "
            "`references/<sub-skill>.md` and follow it. The files it names are sections at the end of that file, "
            "titled with their original path. This skill's own files are `references/arch-orchestrator-<file>.md`. "
            "The question bank, `references/arch-clarify-question-bank.md`, ends with the technology decisions.\n\n")
    (target / "SKILL.md").write_text(header + note + _body(text), encoding="utf-8", newline="\n")
    for path in sorted(p for p in orchestrator.rglob("*") if p.is_file() and p.name != "SKILL.md"):
        name = "arch-orchestrator-" + path.relative_to(orchestrator).as_posix().replace("/", "-")
        (references / name).write_text(path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    for folder in skill_folders():
        if folder.name == "arch-orchestrator":
            continue
        chunks = [f"# {folder.name} (reference)\n\nIn the multi-skill package this is the `{folder.name}` skill.\n",
                  _body((folder / "SKILL.md").read_text(encoding="utf-8"))]
        bank = []
        for path in sorted(p for p in folder.rglob("*") if p.is_file() and p.name != "SKILL.md"):
            rel = path.relative_to(folder).as_posix()
            if rel.startswith("question-bank/"):
                bank.append(f"\n\n<!-- {rel} -->\n\n" + path.read_text(encoding="utf-8"))
                continue
            body = path.read_text(encoding="utf-8") if path.suffix == ".md" and "templates/" not in rel \
                else _fence(path)
            chunks.append(f"\n\n## File: {rel}\n\n{body}")
        (references / f"{folder.name}.md").write_text("".join(chunks), encoding="utf-8", newline="\n")
        if bank:
            bank += [f"\n\n<!-- {p.name} -->\n\n" + p.read_text(encoding="utf-8") for p in _bank_files()]
            (references / f"{folder.name}-question-bank.md").write_text(
                "# arch-clarify question bank (all files)\n" + "".join(bank), encoding="utf-8", newline="\n")
    add_scripts(target, [SHARED_DIR / name for name in SHARED_FILES])
    archive = out / f"arch-workbench-single-{version}.zip"
    zip_folder(target, archive)
    return archive


def check_package(folder: Path) -> list[str]:
    problems = []
    files = [p for p in folder.rglob("*") if p.is_file()]
    if len(files) - 1 > MAX_COMPANIONS:
        problems.append(f"{folder.name}: {len(files) - 1} companion files (max {MAX_COMPANIONS})")
    if sum(p.stat().st_size for p in files) > MAX_SKILL_BYTES:
        problems.append(f"{folder.name}: larger than 10 MB")
    problems.extend(f"{p.name}: larger than 5 MB" for p in files if p.stat().st_size > MAX_FILE_BYTES)
    skill_md = (folder / "SKILL.md").read_text(encoding="utf-8")
    if len(skill_md) > MAX_SKILL_MD_CHARS:
        problems.append(f"{folder.name}: SKILL.md over {MAX_SKILL_MD_CHARS} characters")
    return problems


def check_layouts(layout: str) -> list[str]:
    """Check the generated folders without leaving a package behind."""
    with tempfile.TemporaryDirectory() as tmp:
        out, folders = Path(tmp), []
        if layout in ("multi", "both"):
            build_multi(out)
            folders += sorted(p for p in (out / "multi").iterdir() if p.is_dir())
        if layout in ("single", "both"):
            build_single(out)
            folders.append(out / "single" / "arch-workbench")
        return [problem for folder in folders for problem in check_package(folder)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(WORKBENCH_ROOT / "dist"))
    parser.add_argument("--layout", choices=["multi", "single", "both"], default="both")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)
    problems = check_all()
    if not problems and args.check_only:
        oversized = check_layouts(args.layout)
        problems = {"(layouts)": oversized} if oversized else {}
    if problems or args.check_only:
        print(json.dumps({"ok": not problems, "problems": problems}, indent=2))
        return 1 if problems else 0
    out = Path(args.out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("choose an empty --out directory; existing packages and files are never deleted")
    out.mkdir(parents=True, exist_ok=True)
    built: list[Path] = []
    if args.layout in ("multi", "both"):
        built += build_multi(out)
    if args.layout in ("single", "both"):
        built.append(build_single(out))
    package_problems = []
    for folder in [p for p in (out / "multi").iterdir() if p.is_dir()] if (out / "multi").exists() else []:
        package_problems += check_package(folder)
    if (out / "single" / "arch-workbench").exists():
        package_problems += check_package(out / "single" / "arch-workbench")
    upload, transport = [], []
    for path in built:
        rel = path.relative_to(out).as_posix()
        if path.name.startswith("arch-workbench-skills-"):
            transport.append(rel)
            continue
        with zipfile.ZipFile(path) as archive:
            if "SKILL.md" not in archive.namelist() or len(archive.namelist()) > 100:
                package_problems.append(f"{rel}: need a root SKILL.md and at most 100 files")
        upload.append(rel)
    print(json.dumps({"ok": not package_problems, **wb.build_info(),
                      "built": [p.relative_to(out).as_posix() for p in built], "out": str(out),
                      "coworkUpload": upload, "transportOnly": transport,
                      "problems": package_problems}, indent=2))
    return 0 if not package_problems else 1


if __name__ == "__main__":
    sys.exit(main())
