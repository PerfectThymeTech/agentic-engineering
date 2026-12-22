// Host for the review-triage pre-check script (specs/254-review-history-diagnostic, research.md R3).
//
// Runs the reviewed "Find review threads that need triage" script unchanged, with only the globals
// actions/github-script provides and the script uses, in a restricted node:vm context (R3 Execution context):
// the context's global belongs to its own realm, code generation from strings and Wasm is off, and a bootstrap
// compiled in that context builds every value the script can reach. The only link back to this host is one
// closure-held bridge that takes strings; replies come back as strings. This process holds no token and opens
// no connection: every client call is one JSON line on stdout, answered by the Python parent's read-only
// transport on stdin. Any other global, method, environment read or code-generation attempt is reported to the
// parent as a violation. Node built-ins only.
//
// Limitations (R3): Node documents node:vm as not a security mechanism. This context detects unexpected use by
// the reviewed, digest-pinned script; it isn't a security boundary for untrusted code and doesn't contain a V8
// or Node exploit, stack-trace hooks or resource exhaustion. The empty child environment, the parent's read-only
// transport and the digest pin keep the token and state-changing requests out of reach.
import vm from "node:vm";
import { createInterface } from "node:readline";

// R3 Node runtime: without DONT_CONTEXTIFY, createContext would build an ordinary contextified context. Exit
// before reading the start message, without `done`, so the stage stops and the script never runs.
if (typeof vm.constants?.DONT_CONTEXTIFY !== "symbol") process.exit(70);

const send = message => process.stdout.write(JSON.stringify(message) + "\n");

// Built in the context before the script runs. `bridge` is the only host value it receives; it stays in this
// closure. Returns in-context `start` and `deliver` functions that the host calls with primitives only.
const BOOTSTRAP = String.raw`(function (bridge) {
  "use strict";
  const ALLOWED_GLOBALS = new Set(["github", "context", "core", "process", "undefined", "Array", "Boolean", "Date",
    "Error", "JSON", "Map", "Number", "RegExp", "Set", "String"]);
  const ENV_NAMES = ["GITHUB_WORKFLOW_SHA", "GITHUB_SERVER_URL", "BLOCKED_USERS"];
  const parse = JSON.parse, stringify = JSON.stringify, hasOwn = Object.hasOwn, freeze = Object.freeze;
  const defineProperty = Object.defineProperty, getPrototypeOf = Object.getPrototypeOf;
  const fromEntries = Object.fromEntries, keys = Object.keys, ownGet = Reflect.get;
  const ErrorType = Error, ProxyType = Proxy, PromiseType = Promise, StringType = String;
  const violations = new Set();
  const pending = new Map();
  let next = 0;
  const post = message => { bridge(stringify(message)); };

  // Code generation (the constructor chain, eval, Function, WebAssembly) is a violation even if the script
  // catches the error; the context's codeGeneration options make each attempt throw as a backstop.
  const record = name => ({ get() { violations.add("global"); return undefined; },
    set() { violations.add("global"); }, configurable: false, enumerable: false });
  for (const fn of [function () {}, async function () {}, function* () {}, async function* () {}]) {
    defineProperty(getPrototypeOf(fn), "constructor", record("constructor"));
  }
  for (const name of ["eval", "Function", "WebAssembly"]) defineProperty(globalThis, name, record(name));

  const guard = (target, kind) => new ProxyType(target, {
    get(object, name, receiver) {
      if (typeof name === "string" && !hasOwn(object, name)) violations.add(kind);
      return ownGet(object, name, receiver);
    },
  });
  const call = (name, args) => new PromiseType((resolve, reject) => {
    const id = ++next;
    pending.set(id, { resolve, reject });
    post({ type: "call", id, name, args });
  });
  const deliver = text => {
    const message = parse(text);
    const waiting = pending.get(message.id);
    if (!waiting) return;
    pending.delete(message.id);
    if (message.ok) {
      waiting.resolve(message.value);
    } else {
      const error = new ErrorType("request failed");
      error.status = message.status;
      waiting.reject(error);
    }
  };

  const start = (text, run) => {
    const start = parse(text);
    const repo = freeze({ owner: start.owner, repo: start.repo });
    const sameRepo = params => params?.owner === repo.owner && params?.repo === repo.repo;
    const refuse = () => {
      violations.add("method");
      return PromiseType.reject(new ErrorType("refused"));
    };
    const listEventsForTimeline = guard(function listEventsForTimeline() { return refuse(); }, "method");
    const github = guard({
      rest: guard({
        issues: guard({
          listEventsForTimeline,
          getComment: params => sameRepo(params) && keys(params).length === 3
            ? call("getComment", { comment_id: StringType(params.comment_id) }).then(data => ({ data })) : refuse(),
        }, "method"),
        pulls: guard({
          get: params => sameRepo(params) && keys(params).length === 3 && params.pull_number === start.pr
            ? call("pull", {}).then(data => ({ data })) : refuse(),
        }, "method"),
        repos: guard({
          getCollaboratorPermissionLevel: params => sameRepo(params) && keys(params).length === 3
            ? call("permission", { username: StringType(params.username) }).then(data => ({ data })) : refuse(),
        }, "method"),
      }, "method"),
      paginate: guard({
        iterator(method, params) {
          if (method !== listEventsForTimeline || !sameRepo(params) || params.issue_number !== start.pr ||
              params.per_page !== 100 || keys(params).length !== 4) {
            violations.add("method");
            throw new ErrorType("refused");
          }
          return (async function* () {
            for (;;) {
              const data = await call("timeline", {});
              if (data === null) return;
              yield { data };
            }
          })();
        },
      }, "method"),
      graphql: (query, variables) => typeof query === "string"
        ? call("graphql", { query, variables: variables ?? {} }) : refuse(),
    }, "method");
    const context = guard({
      repo,
      eventName: "workflow_dispatch",
      payload: guard({
        pull_request: undefined,
        review: undefined,
        inputs: guard({ item_number: StringType(start.pr), decision_id: undefined }, "global"),
      }, "global"),
    }, "global");
    const captured = { infos: [], outputs: {}, failed: false };
    const core = guard({
      info: text => { captured.infos.push(StringType(text)); },
      setOutput: (name, value) => { captured.outputs[StringType(name)] = StringType(value); },
      setFailed: () => { captured.failed = true; },
    }, "method");
    const env = guard(fromEntries(ENV_NAMES.map(name => [name, start.env?.[name]])), "env");
    const host = guard({ env }, "global");
    const receiver = guard(freeze(Object.create(null)), "global");
    // Free identifiers resolve through scope first: an unlisted one is a violation and reads as undefined.
    const scope = new ProxyType({}, {
      has(_, name) {
        if (typeof name !== "string" || ALLOWED_GLOBALS.has(name)) return false;
        violations.add("global");
        return true;
      },
      get() { return undefined; },
    });
    const finish = error => {
      const prefix = "Review history: ";
      const report = captured.infos.filter(line => line.startsWith(prefix)).map(line => {
        try { return parse(line.slice(prefix.length)); } catch { return null; }
      });
      post({ type: "done", report: report.length === 1 ? report[0] : null, reports: report.length,
        needs_triage: captured.outputs.needs_triage ?? null, failed: captured.failed, error,
        violations: [...violations].sort() });
    };
    let running;
    try {
      running = PromiseType.resolve(run.call(receiver, scope, github, context, core, host));
    } catch {
      running = PromiseType.reject(null);
    }
    running.then(() => finish(""), () => finish("script error"));
  };
  return freeze({ start, deliver });
})`;

const lines = createInterface({ input: process.stdin, crlfDelay: Infinity });
let started = false;
let link;
let done = false;
// The bridge takes only strings, never throws and returns undefined.
const bridge = text => {
  try {
    if (done || typeof text !== "string") return undefined;
    const message = JSON.parse(text);
    if (message?.type === "done") {
      done = true;
      send(message);
      lines.close();
      process.stdin.destroy();
    } else if (message?.type === "call") {
      send({ type: "call", id: message.id, name: message.name, args: message.args });
    }
  } catch {
    // A malformed message gets no reply; the parent's deadline ends the run.
  }
  return undefined;
};

lines.on("line", line => {
  if (!started) {
    started = true;
    const message = JSON.parse(line);
    send({ type: "hello", env: Object.keys(process.env) });
    const sandbox = vm.createContext(vm.constants.DONT_CONTEXTIFY,
      { codeGeneration: { strings: false, wasm: false } });
    link = new vm.Script(BOOTSTRAP).runInContext(sandbox)(bridge);
    let run;
    try {
      run = new vm.Script("(function (scope, github, context, core, process) { with (scope) { " +
        "return (async function (github, context, core, process) {\n" + message.script +
        "\n}).call(this, github, context, core, process); } })").runInContext(sandbox);
    } catch {
      run = new vm.Script("(function () { throw null; })").runInContext(sandbox);
    }
    link.start(JSON.stringify({ owner: message.owner, repo: message.repo, pr: message.pr, env: message.env }), run);
    return;
  }
  if (!done) link.deliver(line);
});
