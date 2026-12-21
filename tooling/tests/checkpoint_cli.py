"""Offline replay commands. Only the test fixture publishes to its disposable remote."""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tooling.tests import checkpoint_candidate as candidate


def recording(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing recording")
    return json.loads(path.read_text(encoding="utf-8"))


def blocked(reason):
    return dict(stop=True, publish="none", next="human", actor="human", reason=reason)


def run(args):
    work = Path.cwd()
    root = work.parent
    if work.name != "work" or not root.is_relative_to(Path(tempfile.gettempdir()).resolve()):
        raise ValueError("not a fixture")
    marker = root / "checkpoint-fixture.json"
    config = recording(marker)
    caller = config["caller"]
    session = f'{caller["run"]}:{caller["attempt"]}'
    start, now = config["start"], config["now"]
    if not candidate._positive(start, now, caller["run"], caller["attempt"]) or start > now:
        raise ValueError("invalid fixture clock")
    budget = candidate.gates.session_budget({candidate.gates.SESSION_START_ENV: start}, now)
    if args.format == "hook":
        return {"additionalContext": candidate.hook_notice(root, session, budget)}

    if not re.fullmatch(r"specs/[0-9]+-[\w.-]+", config["feature"]):
        raise ValueError("invalid feature")
    feature = work / config["feature"]
    if (args.feature_dir != feature or feature.resolve() != feature or candidate.fixture_root(feature) != work
            or any(path.is_symlink() for path in feature.iterdir())):
        raise ValueError("not a fixture feature")
    if args.command == "progress":
        return candidate.task_progress(feature)

    def read():
        if recording(marker) != config:
            raise ValueError("fixture changed")
        return recording(root / "observation.json")

    status = args.command == "status"
    evidence = candidate.observe(feature, read, caller=caller, required=config["required"],
                                 trusted=lambda c: c["user"]["login"] in config["trusted"],
                                 now=datetime.fromtimestamp(now, timezone.utc), read_only=status)
    state, checkpoint = evidence["state"], evidence["checkpoint"]
    if state is None:
        result = blocked(evidence["reason"])
    elif status:
        result = dict(stop=True, **asdict(candidate.status_decision(feature, state, root, budget)))
    elif args.pending and tuple(args.pending) != evidence["pending"]:
        result = blocked("pending commits do not match the tested batch")
    elif "confirmed" in args.event and evidence["pending"]:
        result = blocked("publication unconfirmed")
    else:
        args.pending = list(evidence["pending"])
        result = candidate.preflight(args, session, budget, state, root)
    if "capacity" in result["reason"]:
        result["reason"] += "; native evidence required (#228)"
    result["checkpoint"] = asdict(checkpoint) if checkpoint else None
    result["details"] = candidate.execution_details(
        checkpoint, evidence.get("capacity"), evidence.get("usage"),
        unfinished=evidence.get("unfinished"), writer=evidence.get("writer"))
    if status:
        return candidate.status_report(feature, evidence, result, caller["repo"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("progress", "budget", "status"))
    parser.add_argument("--feature-dir", type=Path)
    parser.add_argument("--format", choices=("json", "text", "hook"), default="text")
    parser.add_argument("--event", action="append", default=[],
                        help="Only resume and before request work; checkpoint notifications do not.")
    parser.add_argument("--pending", action="append", default=[])
    parser.add_argument("--duration-seconds", type=int)
    parser.add_argument("--outcome", choices=("pending", "failed", "unknown"), default="pending")
    args = parser.parse_args()
    if args.format == "hook" and args.command != "budget":
        parser.error("hook requires budget")
    if args.command == "budget" and args.format != "hook" and not args.event:
        parser.error("budget requires an event")
    try:
        result = run(args)
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError, OverflowError, SystemExit):
        result = blocked("invalid or unavailable checkpoint fixture")
    if args.format == "text" and "markdown" in result:
        print(result["markdown"])
    elif args.format == "text":
        print(" ".join(f"{key}={value}" for key, value in result.items()))
    else:
        print(json.dumps(result))
    return int(result.get("stop", False) and "markdown" not in result)


if __name__ == "__main__":
    sys.exit(main())
