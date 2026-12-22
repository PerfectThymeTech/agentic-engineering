// Host for the review-triage pre-check script (specs/254-review-history-diagnostic, research.md R3).
//
// Runs the reviewed "Find review threads that need triage" script unchanged, with only the globals
// actions/github-script provides and the script uses. This process holds no token and opens no connection:
// every client call is one JSON line on stdout, answered by the Python parent's read-only transport on stdin.
// Any other global, method or environment read is reported to the parent as a violation. Node built-ins only.
import { createInterface } from "node:readline";

const ALLOWED_GLOBALS = new Set(["github", "context", "core", "process", "undefined", "Array", "Boolean", "Date",
  "Error", "JSON", "Map", "Number", "RegExp", "Set", "String"]);
const ENV_NAMES = ["GITHUB_WORKFLOW_SHA", "GITHUB_SERVER_URL", "BLOCKED_USERS"];

const send = message => process.stdout.write(JSON.stringify(message) + "\n");
const violations = new Set();
const pending = new Map();
let next = 0;

const lines = createInterface({ input: process.stdin, crlfDelay: Infinity });
const first = new Promise(resolve => {
  let started = false;
  lines.on("line", line => {
    const message = JSON.parse(line);
    if (!started) {
      started = true;
      resolve(message);
      return;
    }
    const waiting = pending.get(message.id);
    if (!waiting) return;
    pending.delete(message.id);
    if (message.ok) {
      waiting.resolve(message.value);
    } else {
      const error = new Error("request failed");
      error.status = message.status;
      waiting.reject(error);
    }
  });
});

// Each stub answers only the names the reviewed script uses; anything else is a violation.
const guard = (target, kind) => new Proxy(target, {
  get(object, name, receiver) {
    if (typeof name === "string" && !Object.hasOwn(object, name)) violations.add(kind);
    return Reflect.get(object, name, receiver);
  },
});

const call = (name, args) => new Promise((resolve, reject) => {
  const id = ++next;
  pending.set(id, { resolve, reject });
  send({ type: "call", id, name, args });
});

const start = await first;
send({ type: "hello", env: Object.keys(process.env) });
const repo = Object.freeze({ owner: start.owner, repo: start.repo });
const sameRepo = params => params?.owner === repo.owner && params?.repo === repo.repo;
const refuse = () => {
  violations.add("method");
  return Promise.reject(new Error("refused"));
};

const listEventsForTimeline = guard(function listEventsForTimeline() { return refuse(); }, "method");
const github = guard({
  rest: guard({
    issues: guard({
      listEventsForTimeline,
      getComment: params => sameRepo(params) && Object.keys(params).length === 3
        ? call("getComment", { comment_id: String(params.comment_id) }).then(data => ({ data })) : refuse(),
    }, "method"),
    pulls: guard({
      get: params => sameRepo(params) && Object.keys(params).length === 3 && params.pull_number === start.pr
        ? call("pull", {}).then(data => ({ data })) : refuse(),
    }, "method"),
    repos: guard({
      getCollaboratorPermissionLevel: params => sameRepo(params) && Object.keys(params).length === 3
        ? call("permission", { username: String(params.username) }).then(data => ({ data })) : refuse(),
    }, "method"),
  }, "method"),
  paginate: guard({
    iterator(method, params) {
      if (method !== listEventsForTimeline || !sameRepo(params) || params.issue_number !== start.pr ||
          params.per_page !== 100 || Object.keys(params).length !== 4) {
        violations.add("method");
        throw new Error("refused");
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
    inputs: guard({ item_number: String(start.pr), decision_id: undefined }, "global"),
  }, "global"),
}, "global");

const captured = { infos: [], outputs: {}, failed: false };
const core = guard({
  info: text => { captured.infos.push(String(text)); },
  setOutput: (name, value) => { captured.outputs[String(name)] = String(value); },
  setFailed: () => { captured.failed = true; },
}, "method");
const env = guard(Object.fromEntries(ENV_NAMES.map(name => [name, start.env?.[name]])), "env");
const host = guard({ env }, "global");
const receiver = guard(Object.freeze(Object.create(null)), "global");

// Free identifiers resolve through `scope` first: an unlisted one is a violation and reads as undefined.
const scope = new Proxy({}, {
  has(_, name) {
    if (typeof name !== "string" || ALLOWED_GLOBALS.has(name)) return false;
    violations.add("global");
    return true;
  },
  get() { return undefined; },
});

let error = "";
try {
  const run = new Function("scope", "github", "context", "core", "process",
    "with (scope) { return (async function (github, context, core, process) {\n" + start.script +
    "\n}).call(this, github, context, core, process); }");
  await run.call(receiver, scope, github, context, core, host);
} catch {
  error = "script error";
}
const report = captured.infos.filter(line => line.startsWith("Review history: ")).map(line => {
  try { return JSON.parse(line.slice("Review history: ".length)); } catch { return null; }
});
send({ type: "done", report: report.length === 1 ? report[0] : null, reports: report.length,
  needs_triage: captured.outputs.needs_triage ?? null, failed: captured.failed, error,
  violations: [...violations].sort() });
lines.close();
process.stdin.destroy();
