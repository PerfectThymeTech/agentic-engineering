"""Data-only adapter inside the isolated test subject. Never decides a verdict."""

import argparse
from base64 import b64decode, b64encode
from collections import Counter
from dataclasses import fields, is_dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
import json
from pathlib import Path
import socket
import subprocess
import sys
from types import SimpleNamespace


LIMIT = 4 * 1024 * 1024


def encode(value):
    if type(value) in (str, int, bool, float, type(None)):
        return value
    if isinstance(value, datetime):
        return ["datetime", value.isoformat()]
    if isinstance(value, Decimal):
        return ["decimal", str(value)]
    if isinstance(value, Path):
        return ["path", str(value)]
    if isinstance(value, bytes):
        return ["bytes", b64encode(value).decode("ascii")]
    if isinstance(value, Enum):
        return ["enum", type(value).__name__, value.name]
    if isinstance(value, dict):
        return ["counter" if isinstance(value, Counter) else "dict",
                [[encode(k), encode(v)] for k, v in value.items()]]
    if isinstance(value, (list, tuple, set)):
        return ["tuple" if isinstance(value, tuple) else "set" if isinstance(value, set) else "list",
                [encode(v) for v in value]]
    if isinstance(value, subprocess.CompletedProcess):
        return ["process", encode((value.args, value.returncode, value.stdout, value.stderr))]
    if isinstance(value, argparse.Namespace):
        return ["namespace", encode(vars(value))]
    if isinstance(value, Record):
        return ["record", value.kind, encode(value.values)]
    if is_dataclass(value):
        name = type(value).__name__
        data = {f.name: getattr(value, f.name) for f in fields(value)}
        extra = {"Change": ("head", "identity"), "Event": ("key", "reference"),
                 "Measurements": ("runner_seconds",)}.get(name, ())
        return ["record", name, encode(data), encode({k: getattr(value, k) for k in extra}), str(value)]
    raise ValueError("Unsupported observation type")


class Record:
    """Inert driver-side observation, not an instance of a checkout class."""

    def __init__(self, kind, values, extra=None, display=None):
        self.kind, self.values = kind, values
        self.extra, self.display = extra or {}, display

    def __getattr__(self, name):
        if name in self.values:
            return self.values[name]
        if name in self.extra:
            return self.extra[name]
        raise AttributeError(name)

    def __eq__(self, other):
        return isinstance(other, Record) and (self.kind, self.values) == (other.kind, other.values)

    def __str__(self):
        return self.display if self.display is not None else repr(self.values)

    def __repr__(self):
        return repr((self.values, self.extra, self.display))


def decode(data, types):
    if type(data) in (str, int, bool, float, type(None)):
        return data
    if not isinstance(data, list) or len(data) < 2:
        raise ValueError("Invalid observation")
    tag, item, *rest = data
    if tag == "enum" and len(rest) == 1:
        return types[item][rest[0]]
    if tag == "record":
        values = decode(rest[0], types)
        if not isinstance(values, dict) or not all(type(k) is str for k in values):
            raise ValueError("Invalid record")
        if len(rest) == 1 and item in types and is_dataclass(types[item]):
            return types[item](**values)
        if len(rest) == 3 and isinstance(rest[2], str) and item in (
                "Pages", "Evidence", "_DatedGap", "Observation", "Measurements", "Handoffs", "Workload",
                "Instant", "Event", "Interval", "Change", "Issue", "Pull"):
            extra = decode(rest[1], types)
            if not isinstance(extra, dict) or set(values) & set(extra):
                raise ValueError("Invalid record properties")
            return Record(item, values, extra, rest[2])
        raise ValueError("Invalid record fields")
    if rest:
        raise ValueError("Unexpected observation fields")
    if tag in ("dict", "counter"):
        result = {decode(k, types): decode(v, types) for k, v in item}
        if len(result) != len(item):
            raise ValueError("Duplicate field")
        return Counter(result) if tag == "counter" else result
    if tag in ("list", "tuple", "set"):
        return {"list": list, "tuple": tuple, "set": set}[tag](decode(v, types) for v in item)
    if tag == "namespace":
        return argparse.Namespace(**decode(item, types))
    if tag == "process":
        return subprocess.CompletedProcess(*decode(item, types))
    if tag == "bytes":
        return b64decode(item, validate=True)
    return {"datetime": datetime.fromisoformat, "decimal": Decimal, "path": Path}[tag](item)


def send(stream, message):
    raw = json.dumps(message, allow_nan=False, separators=(",", ":")).encode()
    if len(raw) >= LIMIT:
        raise ValueError("Oversized message")
    stream.write(raw + b"\n")
    stream.flush()


def receive(stream):
    raw = stream.readline(LIMIT)
    if not raw.endswith(b"\n"):
        raise ValueError("Missing or truncated observation")
    def invalid(_):
        raise ValueError("Unexpected value in typed protocol")

    # The wire representation uses tagged arrays, never raw JSON objects.
    return json.loads(raw, parse_constant=invalid, object_pairs_hook=invalid)


def serve(fd, suite):
    sys.path.insert(0, "/subject")
    if suite == "latency":
        from tooling.repo import actions_latency as latency
        github = SimpleNamespace(Unavailable=ValueError, Ambiguous=ValueError)
        modules = {"latency": latency}
    else:
        from tooling.repo import sdlc_duration as duration, sdlc_github as github
        latency = SimpleNamespace(read_pages=None, _get_page=None)
        modules = {"duration": duration, "github": github}
    stream = socket.socket(fileno=fd).makefile("rwb")
    stderr = sys.stderr
    types = {name: cls for module in modules.values() for name, cls in vars(module).items()
             if isinstance(cls, type) and (is_dataclass(cls) or issubclass(cls, Enum))}
    readers, caches = {}, {}
    original_pages, original_get = latency.read_pages, latency._get_page

    def fixture(name, *args, **kwargs):
        send(stream, [seq, "fixture", name, encode((args, kwargs))])
        kind, payload = receive(stream)
        if kind == "raise":
            error, values = payload
            cls = {"TimeoutExpired": subprocess.TimeoutExpired, "CalledProcessError": subprocess.CalledProcessError,
                   "FileNotFoundError": FileNotFoundError, "OSError": OSError}[error]
            raise cls(*decode(values, types))
        if kind != "reply":
            raise ValueError("Missing fixture response")
        return decode(payload, types)

    class Gaps(list):
        def append(self, value):
            fixture("append", value)
            super().append(value)

        def extend(self, values):
            for value in values:
                self.append(value)

    class Destination:
        def __init__(self, evidence):
            vars(self).update(vars(evidence))
            vars(self)["gaps"] = Gaps(evidence.gaps)

        def __setattr__(self, key, value):
            fixture("replace", key, value)
            vars(self)[key] = value

    while True:
        request = receive(stream)
        if request == ["close"]:
            return
        seq, op, data, mocks, files = request
        mocks = decode(mocks, types)
        sys.stderr = sys.stdout if mocks["combined"] else stderr
        for name, content in files:
            path = Path(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            if content is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(b64decode(content))
        args, kwargs = decode(data, types)
        module, name = op.split(".")
        latency.read_pages = (lambda *a, **kw: fixture("pages", *a, **kw)) if "pages" in mocks else original_pages
        latency._get_page = (lambda *a, **kw: fixture("get", *a, **kw)) if "get" in mocks else original_get
        github.MAX_PAGES = mocks["max_pages"]
        subprocess.run = lambda *a, **kw: fixture("run", *a, **kw)
        try:
            if module == "reader":
                key, *args = args
                if name == "new":
                    readers[key] = latency.HandoffReader(*args)
                    result = None
                else:
                    reader = readers[key]
                    if name == "add_to":
                        destination = Destination(args[0])
                        reader.add_to(destination)
                        result = latency.Evidence(**vars(destination))
                    else:
                        reader.limited = kwargs["limited"]
                        reader.permissions.update(kwargs["permissions"])
                        result = getattr(reader, name)(*args)
            elif op == "latency.rate":
                result = args[0].rate(*args[1:])
            else:
                if op == "github.connection":
                    args = (lambda cursor: fixture("load", cursor),)
                if op == "latency.collect_history" and "job_cache" in kwargs:
                    kwargs["job_cache"] = caches.setdefault(kwargs["job_cache"], {})
                result = getattr(modules[module], name)(*args, **kwargs)
            response = [seq, "value", encode(result)]
        except (ValueError, SystemExit, github.Unavailable, github.Ambiguous) as exc:
            response = [seq, "error", type(exc).__name__, exc.code if isinstance(exc, SystemExit) else str(exc)]
        sys.stdout.flush()
        sys.stderr.flush()
        send(stream, response)


if __name__ == "__main__":
    serve(int(sys.argv[1]), sys.argv[2])
