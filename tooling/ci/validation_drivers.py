"""Run the reviewed assertion inventory outside the checkout's Linux namespaces."""

import ast
from base64 import b64encode
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from enum import Enum
import functools
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import validation_subject as wire
    from .validation_evidence import INVENTORIES
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import validation_subject as wire
    from validation_evidence import INVENTORIES


MODULES = {"latency": "test_actions_latency", "duration": "test_sdlc_duration"}
QUERY_DIGEST = "a14e81a0a1ba46b28f6a31c3ef01ce0b3a37b50c624a530fc8f792910ba46ca3"
EXCLUSIONS = {
    "latency": {
        ("EvidenceTest", "test_supplement_preserves_live_facts_and_can_link_to_live_triggers",
         "self.assertNotIn('origin', live['events'][0])"),
        ("LiveHandoffTest", "collect", "self.assertNotIn('PRIVATE', repr(vars(reader)))"),
        *(("LiveHandoffTest", "test_rate_limit_skips_uncached_run_and_permission_but_reuses_cached_permission",
           f"self.assertIn({entry}, reader.gaps)") for entry in
          ("('permission', ('unknown',), 'rate limited')", "('actions', (34,), 'rate limited')")),
    },
    "duration": {("CoverageTest", "invoke", "local.assert_not_called()")},
}


@dataclass
class Inventory:
    tree: ast.Module
    project: dict
    harness: set


def inventory(suite, source):
    if hashlib.sha256(source.encode()).hexdigest() != INVENTORIES[suite][0]:
        raise ValueError(f"{suite}: unreviewed assertion inventory")
    tree = ast.parse(source)
    project, harness = {}, set()
    for cls in (item for item in tree.body if isinstance(item, ast.ClassDef)):
        for method in (item for item in cls.body if isinstance(item, ast.FunctionDef)):
            for node in ast.walk(method):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "subTest"):
                    node.func = ast.Call(ast.Name("_observe", ast.Load()),
                                         [ast.Constant(-1), node.func], [])
                    continue
                if (not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute)
                        or not node.func.attr.startswith("assert") or node.func.attr == "assert_invalid"):
                    continue
                expression = ast.unparse(node)
                identity = cls.name, method.name, expression
                if identity in EXCLUSIONS[suite]:
                    harness.add(identity)
                    node.func = ast.Name("_harness_only", ast.Load())
                    node.args, node.keywords = [], []
                else:
                    # The source pin binds each slot to its reviewed expression, including duplicates.
                    slot = len(project)
                    project[slot] = expression
                    node.func = ast.Call(ast.Name("_observe", ast.Load()),
                                         [ast.Constant(slot), node.func], [])
    if harness != EXCLUSIONS[suite] or len(project) != {"latency": 439, "duration": 413}[suite]:
        raise ValueError(f"{suite}: incomplete observation map")
    return Inventory(ast.fix_missing_locations(tree), project, harness)


# Only expose the runtime, adapter, read-only subject modules and private scratch.
# Mount and drop capabilities inside an unprivileged user namespace, never on the host.
ISOLATE = r"""
set -euo pipefail
jail=$1; root=$2; adapter=$3; input=$4; shift 4
mount -t tmpfs -o size=192m,nosuid,nodev tmpfs "$jail"
mkdir -p "$jail"/{usr/bin,usr/lib,lib,lib64,subject/tooling,tmp,dev,proc}
runtime=$(/usr/bin/python3 -I -c 'import sysconfig; print(sysconfig.get_path("stdlib"))')
arch=$(/usr/bin/python3 -I -c 'import sysconfig; print(sysconfig.get_config_var("MULTIARCH"))')
cp -L /usr/bin/python3 "$jail/usr/bin/python3"
cp /usr/bin/setpriv "$jail/usr/bin/setpriv"
ldd /usr/bin/python3 | awk '/^[[:space:]]*\// {print $1}' | xargs cp -L --parents -t "$jail"
mkdir -p "$jail$runtime" "$jail/lib/$arch"
mount -o bind,ro,nodev,nosuid "/usr/lib/$arch" "$jail/lib/$arch"
mount -o bind,ro,nodev,nosuid "$runtime" "$jail$runtime"
mount -o bind,ro,nodev,nosuid,noexec "$root/tooling" "$jail/subject/tooling"
cp "$adapter" "$jail/subject.py"
touch "$jail/dev/null"
mount --bind /dev/null "$jail/dev/null"
mount -t proc -o ro,nosuid,nodev,noexec proc "$jail/proc"
mount -t tmpfs -o size=32m,nodev,nosuid,noexec tmpfs "$jail/tmp"
if test -n "$input"; then cp "$input" "$jail/tmp/input.json"; fi
mount -o remount,bind,ro,nodev,nosuid,relatime "$jail"
ulimit -f 16384
ulimit -c 0
ulimit -t 300
ulimit -v 786432
exec chroot "$jail" /usr/bin/setpriv --bounding-set=-all --inh-caps=-all --ambient-caps=-all \
    --no-new-privs /usr/bin/python3 -I -B "$@"
"""


def isolated(jail, root, *argv, fixture=""):
    if sys.platform != "linux" or (root / "tooling").is_symlink():
        raise ValueError("Linux subject isolation unavailable")
    return ["unshare", "--user", "--map-root-user", "--mount", "--net", "--pid", "--ipc", "--uts",
            "--fork", "--kill-child", "--mount-proc", "bash", "-c", ISOLATE, "subject",
            str(jail), str(root), str(Path(wire.__file__).resolve()), str(fixture), *argv]


class Pages(wire.Record):
    def __init__(self, records, gap=None):
        super().__init__("Pages", dict(records=records, gap=gap))


class Unavailable(Exception):
    pass


class Ambiguous(Exception):
    pass


class ObservationError(Exception):
    """Transport failures must never satisfy an expected subject exception."""


class SubjectError(Exception):
    pass


class Driver:
    def __init__(self, root, tmp, suite):
        self.root, self.tmp = root, tmp
        self.suite = suite
        self.seq = self.reader = 0
        self.caches = []
        self.modules = {}
        self.types = {}
        self.point = "setup"
        self.env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C.UTF-8"}

    @contextmanager
    def start(self):
        with ExitStack() as stack:
            local, remote = socket.socketpair()
            stack.enter_context(local)
            stack.enter_context(remote)
            local.settimeout(30)
            self.stream = stack.enter_context(local.makefile("rwb"))
            self.captures = [stack.enter_context(tempfile.TemporaryFile()) for _ in range(2)]
            jail = stack.enter_context(tempfile.TemporaryDirectory())
            fd = remote.fileno()
            proc = stack.enter_context(subprocess.Popen(
                isolated(jail, self.root, "/subject.py", str(fd), self.suite), stdin=subprocess.DEVNULL,
                stdout=self.captures[0], stderr=self.captures[1], env=self.env, pass_fds=(fd,)))
            remote.close()
            try:
                yield
                wire.send(self.stream, ["close"])
                if proc.wait(timeout=10):
                    raise ValueError("Subject did not close cleanly")
            finally:
                if proc.poll() is None:
                    proc.kill()

    def fixture_path(self, value):
        path = Path(value)
        if (path == self.comparison or path.parent.parent == self.tmp) and path.resolve() == path:
            return path if path.is_file() else None
        raise ValueError("Unrecognized replay fixture")

    def cli(self, cmd, **options):
        args = list(cmd[2:])
        fixture = ""
        if "--replay" in args:
            index = args.index("--replay") + 1
            fixture = self.fixture_path(args[index]) or ""
            args[index] = "/tmp/input.json"
        with tempfile.TemporaryDirectory() as jail, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            result = subprocess.run(isolated(jail, self.root, "/subject/tooling/repo/actions_latency.py",
                                             *args, fixture=fixture), env=self.env, timeout=30,
                                    stdin=subprocess.DEVNULL, stdout=out, stderr=err)
            return subprocess.CompletedProcess(cmd, result.returncode, self.read(out, 0), self.read(err, 0))

    def check_output(self, cmd, **kwargs):
        result = self.cli(cmd)
        result.check_returncode()
        return result.stdout

    @staticmethod
    def read(file, offset):
        size = os.fstat(file.fileno()).st_size - offset
        if not 0 <= size < wire.LIMIT:
            raise ValueError("Invalid stream capture")
        return os.pread(file.fileno(), size, offset).decode("utf-8")

    def call(self, op, *args, **kwargs):
        try:
            return self.exchange(op, *args, **kwargs)
        except SubjectError as error:
            raise error.args[0] from None
        except (ValueError, LookupError, TypeError, OSError, AttributeError, subprocess.SubprocessError) as error:
            raise ObservationError(op) from error

    def exchange(self, op, *args, **kwargs):
        self.point = op
        latency, github = self.modules["latency"], self.modules["github"]
        callbacks = {}
        for key, fn in (("pages", latency.read_pages), ("get", latency._get_page),
                        ("run", github.subprocess.run if op.startswith("github.") or op.startswith("duration.")
                         else latency.subprocess.run)):
            if isinstance(fn, Mock):
                callbacks[key] = fn
        if op == "github.connection":
            callbacks["load"], args = args[0], ()
        if op == "latency.measure_jobs":
            args = (list(args[0]),)
        if "job_cache" in kwargs:
            cache = kwargs["job_cache"]
            self.caches.append(cache)
            kwargs["job_cache"] = next(i for i, value in enumerate(self.caches) if value is cache)
        if op == "reader.add_to":
            dest = args[1]
            callbacks["append"] = dest.gaps.append
            writes = set()

            def replace(key, value):
                if key not in ("events", "actions") or not isinstance(value, list):
                    raise ValueError("Invalid destination")
                dest.values[key] = value
                writes.add(key)
            callbacks["replace"] = replace
        files = []
        if args and op in ("latency.load_evidence", "latency.main"):
            if op == "latency.main":
                argv = args[0]
                paths = [argv[argv.index(k) + 1] for k in ("--evidence", "--replay") if k in argv]
            else:
                paths = [v for v in (args[0].replay, args[0].evidence) if v]
            for path in paths:
                fixture = self.fixture_path(path)
                files.append((str(path), b64encode(fixture.read_bytes()).decode() if fixture else None))
        self.seq += 1
        offsets = [os.fstat(f.fileno()).st_size for f in self.captures]
        mocks = dict.fromkeys(callbacks, True)
        mocks["combined"] = sys.stdout is sys.stderr
        mocks["max_pages"] = github.MAX_PAGES
        wire.send(self.stream, [self.seq, op, wire.encode((args, kwargs)), wire.encode(mocks), files])
        for _ in range(4096):
            seq, kind, *data = wire.receive(self.stream)
            if type(seq) is not int or seq != self.seq:
                raise ValueError("Unexpected observation sequence")
            if kind != "fixture":
                break
            key, payload = data
            values, named = wire.decode(payload, self.types)
            if key not in callbacks or not isinstance(values, tuple) or not isinstance(named, dict):
                raise ValueError("Unrequested fixture")
            try:
                response = callbacks[key](*values, **named)
            except (OSError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as error:
                wire.send(self.stream, ["raise", [type(error).__name__, wire.encode(error.args)]])
            else:
                wire.send(self.stream, ["reply", wire.encode(response)])
        else:
            raise ValueError("Unbounded fixture requests")
        for file, offset, dest_stream in zip(self.captures, offsets, (sys.stdout, sys.stderr)):
            capture = self.read(file, offset)
            if capture:
                if dest_stream in (sys.__stdout__, sys.__stderr__):
                    raise ValueError("Unexpected subject output")
                dest_stream.write(capture)
        if kind == "error":
            tag, message = data
            raise SubjectError({"ValueError": ValueError, "SystemExit": SystemExit,
                                "Unavailable": Unavailable, "Ambiguous": Ambiguous}[tag](message))
        if kind != "value" or len(data) != 1:
            raise ValueError("Missing result")
        value = wire.decode(data[0], self.types)
        if op == "reader.add_to":
            if writes != {"events", "actions"} or not isinstance(value, wire.Record) or value != dest:
                raise ValueError("Inconsistent output destination")
            dest.display = value.display
            return None
        if isinstance(value, wire.Record) and value.kind == "Workload":
            value.rate = functools.partial(self.call, "latency.rate", value)
        return value

    def reader_proxy(self, *args):
        self.reader += 1
        key = self.reader
        self.call("reader.new", key, *args)
        reader = SimpleNamespace(permissions={}, limited=False)
        reader.add_to = functools.partial(self.call, "reader.add_to", key)
        for name in ("_writer", "_run"):
            setattr(reader, name, lambda value, method=name: self.call(
                "reader." + method, key, value, permissions=reader.permissions, limited=reader.limited))
        return reader

    def api(self):
        repo = ModuleType("tooling.repo")
        modules = {"tooling": ModuleType("tooling"), "tooling.repo": repo}
        modules["tooling"].repo = repo
        for key, name, methods in (
                ("latency", "actions_latency", "parse_args utc_instant _history read_pages _get_page load_evidence "
                 "collect_history count_runs group_jobs measure_jobs measure_workload measure_handoffs "
                 "window_runs render_baseline main"),
                ("duration", "sdlc_duration", "Event instant interval mark_overlaps parse_args main"),
                ("github", "sdlc_github", "read_issue read_pull resolve_change recheck get graphql pages connection")):
            module = ModuleType("tooling.repo." + name)
            for method in methods.split():
                setattr(module, method, functools.partial(self.call, f"{key}.{method}"))
            module.subprocess = SimpleNamespace(run=None)
            self.modules[key] = modules[module.__name__] = module
            setattr(repo, name, module)
        latency, github = repo.actions_latency, repo.sdlc_github
        latency.Pages = Pages
        latency.Observation = lambda run, job, spillover: wire.Record(
            "Observation", dict(run=run, job=job, spillover=spillover))
        latency.HandoffReader, latency.__file__ = self.reader_proxy, "actions_latency.py"
        github.Unavailable, github.Ambiguous, github.MAX_PAGES = Unavailable, Ambiguous, 100
        repo.sdlc_duration.Gap = self.types["Gap"] = Enum("Gap", "INCOMPLETE UNAVAILABLE AMBIGUOUS")
        if self.suite == "latency":
            return modules
        source = self.root / "tooling/repo/sdlc_github.py"
        if not source.resolve().is_relative_to(self.root) or source.stat().st_size > wire.LIMIT:
            raise ValueError("Unverified query source")
        query, = [n for n in ast.parse(source.read_text(encoding="utf-8")).body
                  if isinstance(n, ast.ClassDef) and n.name == "Query"]
        queries = {}
        for item in query.body:
            if not isinstance(item, ast.Assign) or len(item.targets) != 1 or not isinstance(item.targets[0], ast.Name):
                raise ValueError("Unverifiable query declaration")
            queries[item.targets[0].id] = ast.literal_eval(item.value)
        if (len(queries) != len(query.body)
                or hashlib.sha256(json.dumps(queries, sort_keys=True).encode()).hexdigest() != QUERY_DIGEST):
            raise ValueError("Changed query inventory")
        github.Query = self.types["Query"] = Enum("Query", queries)
        return modules


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.observations = []
        self.current = "setup"
        self.slot = None

    def startTest(self, test):
        super().startTest(test)
        self.current = test.id()
        self.slot = None

    def observe(self, slot, predicate):
        self.slot = slot
        self.observations.append((self.current, slot))
        return predicate

    def digest(self):
        return hashlib.sha256(json.dumps(self.observations, separators=(",", ":")).encode()).hexdigest()


def exercise(suite, root, reviewed):
    path = reviewed / "tooling/tests" / (MODULES[suite] + ".py")
    plan = inventory(suite, path.read_text(encoding="utf-8"))
    result = Results()
    with tempfile.TemporaryDirectory() as tmp:
        driver = Driver(root, Path(tmp), suite)
        driver.comparison = path.parent / "fixtures/actions_latency/comparison.json"
        case_module = ModuleType(MODULES[suite])
        case_module.__file__ = str(path)
        case_module._observe = result.observe
        case_module._harness_only = lambda: None
        modules = driver.api()
        with patch.dict(sys.modules, modules), driver.start():
            exec(compile(plan.tree, str(path), "exec"), vars(case_module))
            if suite == "latency" and not hasattr(unittest.TestCase, "enterContext"):
                # Python 3.10 lacks TestCase.enterContext; keep each fixture scoped to its case.
                def enter_context(test, manager):
                    value = manager.__enter__()
                    test.addCleanup(manager.__exit__, None, None, None)
                    return value
                case_module.LiveHandoffTest.enterContext = enter_context
            case_module.TemporaryDirectory = functools.partial(tempfile.TemporaryDirectory, dir=tmp)
            case_module.subprocess = SimpleNamespace(**{**vars(subprocess), "run": driver.cli,
                                                        "check_output": driver.check_output})
            tests = unittest.defaultTestLoader.loadTestsFromModule(case_module)
            expected = tests.countTestCases()
            result.failfast = True
            tests.run(result)
            if (not result.wasSuccessful() or result.skipped or result.expectedFailures
                    or result.shouldStop or result.testsRun != expected):
                raise ObservationError(result.current, result.slot, driver.point)
        missing = plan.project.keys() - {k for _, k in result.observations}
        if missing:
            raise ObservationError("missing-site", min(missing))
        receipt = result.testsRun, result.digest()
        if receipt != INVENTORIES[suite][1:]:
            raise ObservationError("incomplete-inventory")
        return receipt


if __name__ == "__main__":
    try:
        count, digest = exercise(sys.argv[1], Path.cwd(), Path(__file__).resolve().parents[2])
        print(count, digest)
    except ObservationError as error:
        # Only driver-defined operation names and trusted test identities, never subject data.
        sys.exit("Unavailable project observation: " + " ".join(map(str, error.args)))
    except (ValueError, LookupError, OSError, TypeError, AttributeError, subprocess.SubprocessError):
        sys.exit("Project observation unavailable; check the reviewed driver and isolation prerequisites")
