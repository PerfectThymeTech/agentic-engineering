#!/usr/bin/env python3
"""Replay read-only sweep discovery against deterministic pull request pages."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import call, patch

import triage_sweep

REPOSITORY = "example/discovery"
HEAD_SHA = "a" * 40
TOOLS = ("git", "gh", "jq", "bash", "timeout")
MARKER = "DISCOVERY_RESULT="


def fixtures() -> list[dict]:
    def pr(number, *, state="open", repo=REPOSITORY, sha=HEAD_SHA):
        return {"number": number, "state": state, "head": {"sha": sha, "repo": {"full_name": repo}}}

    return [
        {"pages": [[]], "expected": []},
        {"pages": [[pr(7), pr(8, state="closed"), pr(9, repo="fork/discovery"), pr(10, sha="b" * 40)]],
         "expected": [7]},
        {"pages": [[pr(9)], [pr(7), pr(9)]], "expected": [7, 9]},
    ]


def replay() -> dict:
    cases = fixtures()
    env = {"GITHUB_REPOSITORY": REPOSITORY, "HEAD_SHA": HEAD_SHA}
    inputs = json.dumps([env, cases], sort_keys=True, separators=(",", ":")).encode()
    endpoint = f"repos/{REPOSITORY}/commits/{HEAD_SHA}/pulls?per_page=100"
    outputs = []
    with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["triage_sweep.py", "--resolve"]), \
            patch.object(subprocess, "Popen", side_effect=RuntimeError("subprocess forbidden during replay")):
        for index, case in enumerate(cases, 1):
            with patch.object(triage_sweep, "gh_pages", return_value=case["pages"]) as pages, \
                    redirect_stdout(StringIO()) as stdout:
                status = triage_sweep.main()
            if status != 0:
                raise RuntimeError(f"resolver failed for case {index}")
            if pages.call_args_list != [call(endpoint)]:
                raise RuntimeError(f"unexpected discovery request for case {index}")
            line = stdout.getvalue()
            if line != f"prs={json.dumps(case['expected'])}\n":
                raise RuntimeError(f"unexpected resolver output for case {index}")
            outputs.append(json.loads(line.removeprefix("prs=")))
    return {"digest": hashlib.sha256(inputs).hexdigest(), "outputs": outputs}


def permission() -> None:
    endpoint = f"repos/{os.environ['GITHUB_REPOSITORY']}/pulls?per_page=1"
    start = time.monotonic()
    try:
        result = subprocess.run(["gh", "api", "--method", "GET", endpoint], timeout=10,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok = result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    print(f"ok={str(ok).lower()}")
    print(f"elapsed_ms={round((time.monotonic() - start) * 1000)}")


def tool_version(tool: str) -> str | None:
    try:
        result = subprocess.run([tool, "--version"], timeout=10, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    version = re.search(r"\d+(?:\.\d+)+", result.stdout.partition("\n")[0])
    return version.group() if result.returncode == 0 and version else None


def probe() -> int:
    versions = {"python": sys.version.split()[0], **{tool: tool_version(tool) for tool in TOOLS}}
    read_ok = os.environ["READ_OK"] == "true"
    try:
        result = replay()
    except RuntimeError:
        result = {"digest": None, "outputs": None}
    evidence = {
        "run_id": int(os.environ["GITHUB_RUN_ID"]), "attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]),
        "sha": os.environ["GITHUB_SHA"], "label": os.environ["LABEL"],
        "versions": versions, "read_ok": read_ok, "read_ms": int(os.environ["READ_MS"]), **result,
    }
    print(MARKER + json.dumps(evidence, separators=(",", ":")))
    return 0 if read_ok and all(versions.values()) and result["outputs"] is not None else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["replay", "permission", "probe"])
    args = parser.parse_args()
    try:
        if args.command == "permission":
            # Pass failures to the token-free step so both jobs still replay.
            permission()
            return 0
        if args.command == "probe":
            return probe()
        print(json.dumps(replay()))
    except RuntimeError as exc:
        print(f"replay failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
