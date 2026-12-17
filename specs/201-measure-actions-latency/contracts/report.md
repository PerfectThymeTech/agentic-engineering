# Report contract

```text
python3 tooling/repo/actions_latency.py --repo OWNER/REPO --window START END
    [--compare START END] [--replay FILE | --evidence FILE]
```

Use UTC ISO 8601 instants with `Z`, start before end. The first window is
the baseline. Reject invalid slugs, traversal, option-like values, malformed
dates or an end after observation. Never execute input, use input as an API
host or follow supplied links. Live reads use the caller's existing GitHub
CLI access. Record one UTC observation instant at collection start.

## Evidence

Both file modes read a local JSON object with `repo` matching `--repo`.
`--replay` makes no network calls. It requires `observed_at`, `runs` and
`jobs` (arrays of GitHub Actions metadata as in the [model](../data-model.md),
including `run_id` and `run_attempt` on jobs). `--evidence` supplements live
reads, not run or job history. Both support these optional arrays:

- `events`: `kind` (`push`, `review`, `task`, `pause`), `id`, `at`, `source`
  (GitHub record reference), plus `pr` and `eligible` for handoff triggers.
  Task IDs include feature and task; cite the completion revision.
- `actions`: `kind` (`dispatch`, `outcome`, `continue`, `start`, `noop`,
  `miss`), `id`, `at`, `source`, `pr`, `trigger_kind`, `trigger_id` and
  `obligation` distinguishing independent expected actions. A `miss` needs
  `final: true` and a source explicitly recording nonfulfillment.
- `coverage`: records of `kind`, `start`, `end`, `complete` and `source`
  for denominators and data streams. Absent coverage is not proof of
  completeness. Never let supplemental input silently override live facts.

Use stable nonempty IDs and source references to the selected repository.
Validate types, kinds, linkage, times and scope. Label caller-supplied
observations and coverage as such. Missing or conflicting facts become
gaps; malformed file structure is an input error. Do not fetch references,
read logs or include raw payloads, bodies or diagnostics in the report.

## Output

Markdown on stdout: identify repository, bounds, observation, inclusion
rule and partial sources. First table: metric, baseline and optional comparison,
covering workload, pickup, execution and all four handoff intervals. Include
valid/eligible counts, median and p95 seconds, gap reasons and spillover.
Follow with stable grouped rows, status and outcome counts, normalized rates
with denominators, and slowest observed examples per metric (break ties by
ID). Use `unavailable` rather than a fabricated zero. Escape labels, control
characters and Markdown; construct links only from validated GitHub identities.

Exit 0 for a report including empty or explicitly partial results, 1 for
unreadable primary history with no usable report, 2 for invalid input.
Errors go to stderr using fixed descriptions, never raw arguments or errors.
