# Changelog

All notable changes to this template are documented here. The format is based
on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the template
follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html). See
[docs/versioning.md](docs/versioning.md) for what each version number means
and how to upgrade a repository created from the template.

## [Unreleased]

## [2.12.1] - 2027-01-02

Agents look for a failing test before it costs another full CI run, and a pull request that is
opened as ready gets its first reviews by itself.

**Nobody has to do anything beyond the usual upgrade steps,** including `gh aw compile`. You need
no new setting, secret or label. Replace the block of agents' rules in
`.github/copilot-instructions.md` as a unit, because the commands now point to it: see the
[upgrade notes from 2.12.0](docs/versioning.md#2120-to-2121).

### Changed

- Review triage takes the purpose of an exempt pull request from its description and the issues
  that it closes. For a rare case it prefers simpler behavior to more code. It asks a person about
  a claim only if a command or a short test can't settle it (#662).

### Fixed

- Before the last commit of an implementation, agents also run the existing tests of what they
  changed. When they continue a pull request, and before converge records the full check as
  `pending`, they look at its last finished run and repair a failure first (#650).
- A pull request that is opened as ready gets its first Copilot review on every base branch, not
  only on the default branch. A feature also gets its first spec-conformance review. Before,
  these missing reviews started only after a change from draft to ready (#661).

## [2.12.0] - 2027-01-01

A feature needs one full CI run less at its end, and the spec-conformance review blocks a merge
only for findings with a real effect, not for a wrong figure in a log.

**Nobody has to do anything beyond the usual upgrade steps,** including `gh aw compile`. You need
no new setting, secret or label. If you adapted `REVIEW.md`, the Spec Kit files or the rules for
agents, read the [upgrade notes from 2.11.0](docs/versioning.md#2110-to-2120).

### Changed

- The last task and the record of convergence go out in one push, so a pull request needs one
  full CI run after its last code commit, not two (#595).
- The spec-conformance review no longer blocks for a wrong value that appears only in a log or
  a measurement, or for a missing document without an effect. A missing approval still blocks
  (#596).
- The expected outcome of a bug is what its regression test shows. Figures of a later live run
  belong in the success criteria, so they don't cost a second approval (#598).

### Fixed

- The table of the spec-conformance review names the file and the line again, instead of
  "link unavailable" (#597).
- The README names the oldest Git version that works: 2.38. With an older one,
  converge can't record its final proof, and the message doesn't say why (#606).
- The template's own CI runs the harness tests with only the files that a project checks out.
  So a test that needs another file fails here, not in your project (#607).

## [2.11.0] - 2026-12-31

Pull requests get through faster when runners are scarce, and reviews block a merge only for
findings with a real effect. The changes come from one busy day of real use.

**An administrator sets one value once:** the merge queue's limit of 180 minutes. Everything
else comes with the usual upgrade steps, including `gh aw compile`, and you need no new secret
or label. If you adapted `ci.yml`, a review workflow or `REVIEW.md`, read the
[upgrade notes from 2.10.0](docs/versioning.md#2100-to-2110). They also say what hasn't been
seen in real use yet.

### Changed

- The merge queue waits up to 180 minutes for the checks, not 60, because time without a free
  runner counts, too. A repository administrator has to apply the new value once: see the
  [upgrade notes](docs/versioning.md#2100-to-2110) (#562).
- `Harness checks` are skipped if a pull request changes none of the files that they read, for
  example if it changes only your product. The files are listed in `ci.yml` (#562).
- Four additions to the instructions (#559):
  - Reviewers don't ask for tests of how instructions for agents are worded.
  - A principle that sets its own level, review or proof gets its own line in the plan's
    Constitution Check, with what is due before approval and before the merge. Analyze
    checks it.
  - The comments that the 🔔 suggests, and the rules for review fixes, tell Copilot to work
    on the same branch instead of opening another pull request.
  - The troubleshooting says what to do when Copilot *couldn't run its full agentic review*.
- The spec-conformance review blocks less often. A missing test for behavior that is right, or
  a violated principle without effect, is now a note in its text: no thread, and no "Changes
  requested". Read the notes before you merge (#563).
- `sdd:spec-changes-requested` also goes when you answer the findings while the review's run is
  still finishing (#563).
- Review triage may run `shellcheck` (#563).

### Fixed

- *Spec Kit sync* records the right hash of a skill that it has just changed, so
  `specify integration status` no longer reports the skill as modified (#544).
- A cancelled triage round no longer blocks its pull request until someone removes
  `sdd:review-triage`: the next triage sweep removes the label and reruns the failed
  `SDD gates` (#558).
- Labels other than `sdd:re-review` no longer start a job of the spec-conformance review.
  Each one waited for a runner only to find that it had nothing to do (#558).
- The last job of review triage waits at most a minute for a running `SDD gates` instead of
  six, and not at all for a queued one. If the gates fail later on a round that is over, they
  start the sweep, which reruns them once (#558).
- A failed or cancelled `SDD gates` run no longer blocks the merge after a newer one passed.
  The passed run reruns it once, no matter which of the two a push, a label or a review
  started. Before, only a run started by a review did that (#571).

## [2.10.0] - 2026-12-30

The gate ledger is readable again: the record that converge leaves in it is about a tenth of
its size. Converge itself got simpler, because every pass now compares the whole feature. It
also asks which test covers what you approved.

**You have nothing to do by hand,** unless you customized the converge command. The usual
upgrade steps are enough, and you need no new repository setting, secret or label. Ledgers
that already exist stay valid. So far, one feature has converged with the new text, in the
template's repository, and the questions from #541 are newer than that run. See the
[upgrade notes from 2.9.1](docs/versioning.md#291-to-2100).

### Changed

- The record that converge writes to `gates.md` at the end is about a tenth of its size:
  2,400 characters instead of 20,500 for a typical feature, and less than 5,000 for the
  largest one so far. It names only what differs from the pass. Older records stay valid
  as they are (#528).
- Every converge pass compares the whole feature. The passes that compared only a part are
  gone, because almost no agent used them. The converge skill is 41 lines shorter. A clean
  pass is still the final one (#535).
- Converge also asks which test covers each approved answer and each behavior in the plan,
  and it reads the complete diff. Its text now says how to record a skipped check, and that
  it waits for CI if the pull request doesn't target the default branch (#541).

## [2.9.1] - 2026-12-30

This patch release fixes three things that held up finished work or a new start:
reviews that reported a check which was still running, finished pull requests that failed in
the merge queue because of a line number, and issues that didn't start a second time.

The usual upgrade steps are enough, unless you adapted `REVIEW.md`, `sdd-intake.md` or
`assess-intake.md`. You need no new repository setting, secret or label. See the
[upgrade notes from 2.9.0](docs/versioning.md#290-to-291).

### Fixed

- Reviews no longer report a required check that is queued, running or failed as a finding,
  because the merge waits for it anyway. If you adapted `REVIEW.md`, take over the point
  about required checks in *SDD pull requests* and remove "A failed check is a finding" (#518).
- A finished pull request no longer fails in the merge queue because another one added lines
  above a text that its spec cites by line numbers. If a cited text has really changed, the
  message names the citation (#524).
- `sdd:ready` and `assess:ready` start Copilot again on an issue whose pull request was
  closed. If Copilot's pull request is still open, the intake links it. It says that Copilot
  is starting only once Copilot is assigned. If you adapted `sdd-intake.md` or
  `assess-intake.md`, take over the changes and run `gh aw compile` (#507).

## [2.9.0] - 2026-12-30

The merge queue no longer repeats the harness tests either, if the pull request has just
passed them with exactly the same files. The daily dashboard shows scheduled workflows that
fail, which nobody notices otherwise. Answering an agent's questions and finishing a feature
need fewer extra rounds.

**If you adapted `ci.yml`, the upgrade pull request must contain two new lines there.**
Without them, `Harness checks` fails. If you adapted `sdd-dashboard.md` or
`sdd-review-triage.md`, take over their changes, too. Otherwise the usual upgrade steps are
enough. You need no new repository setting, secret, label or token. See the
[upgrade notes from 2.8.0](docs/versioning.md#280-to-290).

### Added

- The daily dashboard lists scheduled workflows whose last run on the default branch
  failed or was cancelled, and since when (#499).

### Changed

- `Harness checks` is skipped like `Project checks` if only `specs/` changed or the same
  files were already tested, also in the merge queue and on `main` (#503).

### Removed

- `enable-agentic-workflows.sh` no longer looks for old Copilot Automations, which
  stopped it in public repositories. The option `--delete-automations` is gone.
  `--skip-automations` is still accepted in 2.9.0, but does nothing (#502).

### Fixed

- An answer without the list's ID, such as `@copilot Q1: A`, counts if the pull request
  has had only one list of questions. After an earlier list, the refusal shows the
  complete answer to copy (#497).
- Converge no longer needs the number of the CI run that it doesn't wait for. Code and
  ledger go out in one push, so the run isn't cancelled (#498).
- Azure without previews, or before you have created the GitHub environment `preview-1`:
  a pull request no longer gets a failed run and a comment (#501).
- The [Azure guide](docs/azure.md) names two more rights to ask the platform team for, says
  how agents get Terraform, and what to do if your CI workflow isn't called `CI`. The check of
  a stage says that it can't see the rights on the network (#501).

## [2.8.0] - 2026-12-30

Agents cancel fewer test runs, because they merge the default branch only when there is
a reason. There is also a start for projects in Azure. It's switched off, and nobody has
tried it in Azure yet.

**You have nothing to do by hand,** unless you adapted `REVIEW.md` or want to use Azure.
The usual upgrade steps are enough, and you need no new repository setting, secret, label
or token. See the [upgrade notes from 2.7.0](docs/versioning.md#270-to-280).

### Added

- **A start for projects in Azure**, switched off. The [Azure guide](docs/azure.md)
  explains the stages `int`, `dev`, `tst` and `prd`, has the list for your platform team,
  and names [what isn't tested](docs/azure.md#what-isnt-tested) yet. The new folder
  `infra/` has the Terraform for all four stages and a small example app (#476).
  - **Deployment:** once you [turn it on](docs/azure.md#turn-it-on), one workflow tests a
    pull request in a preview place, writes the result into the pull request, and deploys
    `main` to `int`. A command that only reads tells you what is missing in Azure.
    Deployments to `dev`, `tst` and `prd` are not included in v2.8.0 and are planned
    separately in #493. The preview and `int` workflow was added in #483.
  - **Without Azure,** you have nothing to do. You see one grey, skipped run after each CI
    run. It starts no machine.
  - **With Azure,** bring in `infra/` once after the upgrade: an upgrade doesn't copy that
    folder.
- `REVIEW.md` has a new point *Infrastructure* for changes to what runs in the cloud:
  permissions, open networks, data that could be lost, and monthly cost (#476).

### Changed

- Agents merge the default branch only for a conflict, for something they need from it,
  or, on resume, if the agents' rules changed there. Before, every pause and resume did
  it, and each merge restarted CI. A pause now pushes once instead of twice (#490).

## [2.7.0] - 2026-12-30

Pull requests get through faster. The merge queue no longer repeats tests that the pull
request has just passed with exactly the same files. Agents can finish while CI is still
running; the merge still waits for it. Three small fixes make triage and notices more
reliable.

**Two things don't happen by themselves:**

- Agents finish while CI is running only if your working rules contain one exact line.
- If you adapted `ci.yml`, check that the job *Changed files* and the end of
  `Project checks` are the new ones.

See the [upgrade notes from 2.6.1](docs/versioning.md#261-to-270). You need no new
repository setting, secret, label or token.

### Changed

- The merge queue skips `Project checks`, and the jobs that use *Changed files*, if a
  green CI run of the same pull request has tested exactly the same files. The log
  links that run. If `main` moved, for pull requests from forks, or if anything is
  unclear, everything runs (#481).
- Converge no longer waits for CI if you name the required check that runs your full
  suite under *This project's working rules*. It records the check as `pending` and
  finishes. A failed or missing check stays a gap, and reviewers don't report a
  pending one (#480).
- The agent no longer pushes a commit that changes only `specs/` while CI tests its
  code, because that cancels the run (#480).

### Fixed

- A mistyped thread ID in triage's output no longer discards the whole round: the
  thread comes from the reply that the resolution refers to. If a round still stops,
  the comment on the pull request gives the reason (#477).
- `tooling/repo/pull_requests.py status` shows when a pull request waits for a
  person's answer, and which workflow is running while a required check hasn't
  started yet (#478).
- No 🔔 about used-up spec-conformance reviews if a person answered all findings of
  the last one with `triage: fixed` or `triage: reject` (#479).

## [2.6.1] - 2026-12-29

With this patch release, reviews report fewer needless findings: a gap that lasts only
a moment is no finding anymore, and neither is what a person left as it is on purpose
when they fixed something. Security or privacy holes and lost data stay exceptions.

The usual upgrade steps are enough, unless you adapted `REVIEW.md`. See the
[upgrade notes from 2.6.0](docs/versioning.md#260-to-261).

### Fixed

- Review findings about a gap between a check and the next step now say how long
  it usually lasts, based on the code. A gap of a moment is no finding, unless one
  event in it usually causes the next. The exception for security or privacy holes
  and lost data still applies (#463).
- If a person's `triage: fixed` reply leaves something as it is on purpose and says
  why, later reviews don't report it again, whatever causes it. The same exception
  applies (#465).
- The setup guide says
  [which jobs on `main`](docs/setup.md#skip-your-expensive-jobs-when-only-specs-changed)
  need a condition of their own (#460).

## [2.6.0] - 2026-12-29

With this minor release, reviews stay with problems that happen in normal use. After
a merge, `main` no longer repeats the tests that the merge queue has just run, and
review triage no longer loses its fixes while it waits for a last test. One
command shows every open pull request and what it's still missing.

**Does your `Project checks` job only collect the results of other jobs? Then change
its condition in the same upgrade.** Otherwise it fails on `main` after every merge.
[Step 1 of the upgrade notes](docs/versioning.md#250-to-260) shows the line.

You need no new setting, secret, label or permission. After the upgrade, merge the
default branch into open pull requests.

### Added

- **An overview of all open pull requests.** `tooling/repo/pull_requests.py status`
  shows for each one whether it's ready to merge or what is missing. `answer`
  settles many review findings at once, in the right order and without a triage
  round ([process guide](docs/process.md#an-overview-and-many-answers-at-once)). If
  you adapted the human gates in `.github/copilot-instructions.md`, take over the
  sentences on posting a person's decisions (#449).
- **Two optional principles.** The setup guide has
  [ready texts](docs/setup.md#optional-principles) for accessible web pages and for
  evaluations of AI behavior. Copy them into your constitution if you need them
  (#448).

### Changed

- **No second test run after a merge.** `ci.yml` no longer tests a commit again that
  the merge queue has just tested: `Project checks` and the jobs that use *Changed
  files* are skipped on `main`. After a direct push, everything still runs. If your
  `Project checks` only collects other jobs, change its condition as in the
  [example](docs/setup.md#skip-your-expensive-jobs-when-only-specs-changed) (#440).
- **Fewer findings about cases that never happen.** A BLOCKING or MAJOR finding about
  behavior says how it happens in normal use, and code that can't be reached is no
  finding. A follow-up review settles a finding when the reported case no longer
  happens. If you adapted `REVIEW.md`, take over the whole section *How serious a
  finding is*, because the reviewers' instructions refer to it (#439).
- Shared files name the constitution's principles instead of numbering them. If you
  changed the numbers in `REVIEW.md`, `spec-reviewer.agent.md` or
  `docs/diagrams/parallel-work.md`, you can now take over these lines unchanged, as
  long as your principles have the same names (#441).
- New tests that depend on time, focus, a connection or load wait for a condition
  that the page or the program shows, never for a fixed time (#447).
- The merge queue waits up to 60 minutes for the required checks instead of 30. The
  upgrade doesn't change your repository's setting: run `setup-repo.sh` again if you
  want the new value (#446).
- `.gitignore` also covers local environment files, private keys, Terraform state,
  Kubernetes credentials, and common dependency, build and report folders. The
  upgrade commands don't change this file, so
  [take over the lines by hand](docs/versioning.md#250-to-260) (#445).

### Fixed

- Review triage no longer loses its fixes when it queues a reply before the last test
  run. It now queues everything at the end, and gh-aw waits 10 minutes instead of 2
  before it ends a quiet agent. If that still happens, the comment on the pull
  request says so (#454).
- If a pull request becomes a draft again during a review triage round, the round
  publishes nothing and ends normally, without a failure comment (#443).
- If a feature builds on another open pull request, the status block now names that
  one under **Builds on**, and reviewers leave its unchanged files alone. You no
  longer have to write `Builds on #123` yourself, unless one of the two has no
  feature directory (#442).

## [2.5.0] - 2026-12-29

This minor release makes reviews and sessions shorter. `REVIEW.md` says how serious
a finding is, reviewers name every place of the same mistake at once, and you
write your project's own working rules down once instead of repeating them in every
approval.

You need no new setting, secret, label or permission. If you adapted `REVIEW.md`
or `.github/copilot-instructions.md`, take over the new sections. After the
upgrade, merge the default branch into open pull requests. See the
[upgrade notes from 2.4.0](docs/versioning.md#240-to-250).

### Added

- **Your project's own working rules.** `.github/copilot-instructions.md` has a
  section for them, which upgrades keep. Also name your quick check and your full
  test suite there. The agent follows this section, so `@copilot approve` is enough
  to start the implementation (#423).
- **How serious a finding is.** `REVIEW.md` says what BLOCKING, MAJOR and MINOR
  mean. A missing test for behavior that is right is MAJOR, no longer BLOCKING
  (#421).
- **How your project reads a rule.** When reviewers read a rule in different ways,
  record in `REVIEW.md` which reading applies. Reviews then don't raise it again.
  Upgrades keep your entries (#421).

### Changed

- After each task, the implementing agent runs the quick check and the tests that
  the task names, and leaves the full suite to CI. The converge pass still needs a
  full result. The agent also merges the default branch before the first task, and
  never a commit of the merge queue (#423).
- Reviewers list every place of the same mistake in one finding, and whoever fixes
  it fixes all places together (#422).
- The converge pass and `REVIEW.md` ask three more questions: What happens when
  something changes while the code waits? Which test fails if an acceptance
  scenario breaks? Which test runs both real sides where two parts of the project
  exchange data? (#402, #424)
- New tests that depend on time, focus, a connection or load run at least 10
  times before the commit. The process guide says
  [what to do when a test fails at random](docs/process.md#when-ci-fails-after-convergence)
  (#403).
- Review triage reads the constitution and `REVIEW.md` from the base branch, as the
  spec-conformance review does. A pull request can't change the rules for its own
  findings (#421).

### Fixed

- `gates.py check` finds the commit of every recorded reproduction and
  regression. For some entries, it found none or a wrong one and called the
  evidence stale or missing (#419).
- A cited requirement, chapter or line range stays valid when another part of the
  document changes. Before, such a change on `main` reset an approved repair
  (#427).

## [2.4.0] - 2026-12-28

In this minor release, pull requests say more often why they stand still: when a
check failed in the merge queue, when a draft has a merge conflict, and when a
review or triage round failed. A feature can also build on another open pull
request, and `triage: fixed` says that a finding was right.

You need no new setting, secret, label or permission. After the upgrade, merge
the default branch into open pull requests. A review or triage run now has a
limit of 400 AI credits. See the
[upgrade notes from 2.3.3](docs/versioning.md#233-to-240).

### Added

- `triage: fixed <commit or reason>` says that a finding was right and is fixed.
  Resolve the thread first, and it's done at once: no triage round starts and
  `SDD gates` checks again. Until now, only `triage: reject` did that, so many
  correct findings were recorded as rejected. If you adapted `REVIEW.md` or the
  human gates in `.github/copilot-instructions.md`, take over the new sentences
  (#401).

### Changed

- The spec-conformance review and review triage no longer open an issue when they
  fail. The pull request says so instead, also when the agent failed or never
  started, or when the review reached its daily AI limit (#405).

### Fixed

- A feature can [build on another open pull request](docs/process.md#working-in-parallel).
  In a draft, `SDD gates` only names the pull request to merge first, and
  automatic continuation works. Write `Builds on #123` in the description, so
  that reviewers don't report the other feature's files (#397).
- Cancelled reviews and triage rounds use up less of the daily AI limit. gh-aw
  counts the most that one run may use when it has no usage data. That is now 400
  credits instead of 1,000, and no run may use more (#399).
- The [setup guide](docs/setup.md#one-source-for-the-agents-rules) says where the
  profiles of the reviewer and review triage load from, and that open pull
  requests need the default branch merged to use a change (#406).
- The text of a spec-conformance review names the file and line of each finding
  without a dead `#aw_` link to its comment (#395).
- The upgrade notes [from 2.3.1 to 2.3.2](docs/versioning.md#231-to-232) say that
  open pull requests need the upgraded default branch for the new review rules.
  They said the opposite (#395).
- A draft with a merge conflict no longer stands still. When no Copilot session
  runs there, automatic continuation starts the next one, or you get the usual
  conflict notice (#398).
- When a check fails in the merge queue and GitHub removes the pull request, a 🔔
  names the check that failed first and what to do. It goes away once you queue
  the pull request again or push to it (#400).

## [2.3.3] - 2026-12-28

This patch release fixes the reviews in three places. Pull requests in a stack
are reviewed like any other, triage leaves the template's files alone when you
upgrade, and it no longer objects again to a decision that you confirmed.

You need no new setting, secret or label. In the upgrade pull request itself,
answer findings in template files yourself, because your old triage still runs
there. See the [upgrade notes from 2.3.2](docs/versioning.md#232-to-233).

### Fixed

- In a pull request that upgrades a repository to a newer template version,
  review triage no longer changes the template's files. It rejects such a finding
  or asks you (#385).
- `triage: reject` in a resolved thread needs no triage round anymore, also when
  triage had fixed the finding and resolved the thread itself (#385).
- The [upgrade steps](docs/versioning.md#upgrade-a-repository-created-from-the-template)
  keep the `.registry` entries of your own extensions and presets (#385).
- A pull request with another one stacked on it is reviewed and triaged like any
  other. Before, its spec-conformance review and triage rounds could be skipped
  without naming the stack as the reason, even when the pull request on top was
  already merged or closed. `sdd:re-review` and `triage:` replies then had no
  effect (#389).
- Review triage accepts a decision that you confirm. It may question
  `triage: apply` or your instructions once. After that, it carries them out, or
  closes the thread if a verified fix is already there, and names its doubt in
  one sentence. Before, it could escalate the same objection again (#391).

## [2.3.2] - 2026-12-27

This patch release fixes two things in the reviews. A repair of one fault isn't
blocked anymore because the fault breaks several requirements, and two reviews
that run at the same time now lead to one triage round instead of two.

The usual upgrade steps are enough unless you customized `sdd-spec-review.md`.
See the [upgrade notes from 2.3.1](docs/versioning.md#231-to-232).

### Fixed

- A repair of one fault stays lightweight when the fault breaks several approved
  requirements. The spec-conformance review used to block it, although
  `SDD gates` had selected that track (#376).
- When both reviews of a pull request run at the same time, one triage round
  handles the findings of both. Before, Copilot's findings got a round of their
  own a few minutes earlier. The round also starts when the spec-conformance
  review fails or is cancelled. If you customized `sdd-spec-review.md`, take it
  together with `tooling/ci/` (#378).

## [2.3.1] - 2026-12-27

This patch release fixes one bug in `SDD gates` in the merge queue. The usual
upgrade steps are enough, and open pull requests need no update. See the
[upgrade notes from 2.3.0](docs/versioning.md#230-to-231).

### Fixed

- `SDD gates` no longer fails in the merge queue when several queued pull
  requests change neighbouring lines. It merges only the pull request itself, as
  GitHub does, and no longer the ones ahead a second time (#373).

## [2.3.0] - 2026-12-27

After fixes, the spec-conformance review no longer starts over: it looks at the
earlier findings and at what changed since. And if you prefer to have all
findings fixed in one go, review triage can now wait until you ask for it.

The usual upgrade steps are enough unless you customized the review workflows.
See the [upgrade notes from 2.2.1](docs/versioning.md#221-to-230).

### Added

- With the repository variable `SDD_TRIAGE=on-request`, review triage no longer
  starts by itself after a review or a reply. Add `sdd:re-triage` when you want a
  round ([setup](docs/setup.md#review-triage-on-request)). Without the variable,
  nothing changes (#369).

### Changed

- The spec-conformance review that starts by itself after fixes is now a
  [follow-up](docs/process.md#the-next-review-after-fixes). It checks the earlier
  findings, what the pull request changed since the last review, and what that
  breaks. Anything else is a note in the review's text, which doesn't block the
  merge, so read the notes before you merge. The first review and `sdd:re-review`
  still check everything (#368).

## [2.2.1] - 2026-12-27

This patch release fixes one bug in `SDD gates`. After upgrading, rerun checks
that are red because of this bug. If the pull request changes `tooling/ci/`,
update its branch from the upgraded default branch first. See the
[upgrade notes from 2.2.0](docs/versioning.md#220-to-221).

### Fixed

- `SDD gates` compares a pull request with its target branch as it is now. A
  branch that had merged a commit before it reached the default branch stayed
  red, because the commit's features counted as part of the pull request.
  Automatic continuation, the next review and the status block had the same
  problem (#364).

## [2.2.0] - 2026-12-26

With this release you have less to restart by hand. Copilot sessions work until
their time is nearly up, the next review after fixes starts by itself, and your
replies and pushes no longer stop a review triage round.

Follow the usual upgrade steps, then merge the upgraded default branch into open
feature pull requests. The
[upgrade notes from 2.1.0](docs/versioning.md#210-to-220) have the details, also
for customized workflows.

### Changed

- Copilot gets further in one session. It goes on with the next phase, and then
  compares the code with the spec (converge), until fewer than 12 minutes
  remain. Before, it paused after one phase or 10 tasks. Converge also accepts a
  passing check of the pull request instead of running the tests again. Local
  sessions have no time limit, so they no longer pause between phases (#339).
- The [next review](docs/process.md#the-next-review-after-fixes) starts by
  itself. When every finding is closed and code changed, `SDD gates` removes
  `sdd:spec-changes-requested` and starts the reviews that are missing, no matter
  who fixed the findings. After two automatic reviews of a kind, you decide
  whether you want another. If code changed after the second spec-conformance
  review requested changes, a 🔔 says so. For Copilot, the `SDD gates` summary
  lists the files that changed since (#340).
- Rejecting an escalated finding is quicker. Resolve its thread first, then reply
  `triage: reject <reason>`, and it's done without a triage round. If an earlier
  `SDD gates` run is still red, a passed one now reruns it for you, and triage
  reruns only the runs that the merge box counts (#343).
- You answer fewer questions. Clarify picks a layout or diagram itself when it has
  a clear recommendation and names it, and your approval confirms it. A branch
  with outdated review automation is now a line in an open notice, not a comment
  of its own (#346).
- `setup-repo.sh` sets a daily limit of 15,000 AI credits for each agentic
  workflow if you have none. That
  [allows more AI use](docs/setup.md#daily-ai-credit-budget) than gh-aw's own
  5,000. It never changes a limit you set (#350).

### Fixed

- Review triage rounds no longer get lost. If you reply in a thread during a
  round, only that thread waits for the next one. If you push, the round starts
  again on the new commit. If the daily AI limit skips a round, the pull request
  says so and tells you how to start it again (#341, #350).
- If your `Project checks` only collects the results of other jobs, the skip
  condition from the 2.1.0 guide could let a failed job pass. The guide now
  [shows the right one](docs/setup.md#skip-your-expensive-jobs-when-only-specs-changed)
  (#346).
- A valid finding that Copilot closed as "won't fix" waits for a person, even if
  nobody answered it (#346).
- When a spec lacks its `sdd-scope` block, `SDD gates` says so and how to add it,
  instead of listing about 25 pieces of missing evidence. Review triage may use
  `jq`, and says that something blocks the merge only when a check does (#346).
- A pull request that became ready during a merge conflict gets its first review
  once the conflict is resolved (#340).
- The summary of a feature pull request describes the finished feature, not the
  current stage, so you no longer have to edit it. A duplicate or incomplete
  issue reference no longer stops the status block from updating (#344).
- Secret scanners such as `detect-secrets` no longer flag new hashes in specs
  and ledgers, which now start with `commit:` or `sha256:`. Existing files stay
  valid, but a scanner can still flag the hashes in them (#345).

## [2.1.0] - 2026-12-26

With this release you wait less and get fewer comments. Notices come only when
something new needs you, review triage asks for fewer replies and pushes only
fixes, CI skips `Project checks` when only specs changed, and the next Copilot
session starts sooner with automatic continuation on.

Follow the usual upgrade steps. After the merge, add one new point to your
constitution and merge the upgraded default branch into open feature pull
requests. The [upgrade notes from 2.0.1](docs/versioning.md#201-to-210) have
the details, also for customized files.

### Changed

- In a pull request, CI skips `Project checks` when only files under `specs/`
  differ from the base or from the last green commit. The merge queue and
  `main` still run everything. If you customized `ci.yml`, see the
  [upgrade note](docs/versioning.md#201-to-210) (#342).

### Fixed

- `SDD intake` and `Assess intake` take a runner only for their own label
  (`sdd:ready`, `assess:ready`). Until now, every label on an issue started two
  jobs that did nothing and delayed the real intake (#346).
- Review triage counts only rounds that pushed a fix towards its limit of two,
  and starts again after a person's decision or someone else's push. An open
  approval question no longer holds back unrelated fixes. Triage no longer
  writes its rounds to `gates.md`, so a round without a fix pushes nothing. The
  counter `review_rounds` is gone; existing ledgers may keep it (#336).
- Resolved review threads no longer need a reply each. A thread that its own
  reviewer or a person with write access resolved is handled, unless a
  `triage: apply` or `triage: <instructions>` in it is still open. A passing
  check of the pull request now proves that a finding is fixed, triage records
  it as fixed instead of rejected, and with more than 30 threads the next round
  starts by itself. If you customized the triage files, see the
  [upgrade notes](docs/versioning.md#201-to-210) (#335).
- The next Copilot session no longer starts late or twice. `SDD gates` starts
  the triage sweep only when it has something to do, and at most one sweep per
  pull request waits. `@copilot+<model> continue` counts as your own
  continuation, and the automatic comment keeps the model you last named. With
  automatic continuation on, see the
  [upgrade note](docs/versioning.md#201-to-210) for open pull requests (#338).
- One rule now says whose answers and approvals count, for everyone who checks
  them: *Who decided* in `REVIEW.md`. The posting account's access decides, also
  when an agent posted it under a person's standing instruction. The
  spec-conformance review no longer blocks such approvals, raises settled
  decisions again or asks for a restart when the approval came after the first
  tasks. The constitution (3.0.2) refers to the rule. If you have your own,
  [add the rule there too](docs/versioning.md#201-to-210) (#334).
- `SDD conflicts` scans no longer wait behind the scans of every other branch,
  which could take up to 50 minutes. Each branch has its own queue, where a
  newer push replaces the waiting scan. Open pull requests get this once they
  merge the default branch (#332).
- 🔔 notices come less often and name only what is open. Each pull request has
  one notice comment for questions, approvals, escalated threads, conflicts and
  finished drafts. It's edited, and replaced only when something new needs you.
  No notice comes after you answered. When a pull request becomes ready, you get
  only GitHub's review request (#337).

## [2.0.1] - 2026-12-26

This patch release needs no action beyond the usual upgrade steps. The
[upgrade notes from 2.0.0](docs/versioning.md#200-to-201) say what to check if
you customized the guides, workflows or review rules, or let agents post triage
decisions, and how open feature pull requests get the fixes.

### Changed

- `docs/setup.md` and `docs/process.md` are less than half as long. Setup
  starts with one list of steps, and process follows one feature from issue to
  merge. The upgrade guide now says to update your constitution in a second
  pull request, after the upgrade (#308).

### Fixed

- `docs/process.md` and `docs/setup.md` no longer link into the template's own
  `specs/`, which your copy doesn't have. The last command for
  [open feature pull requests](docs/versioning.md#open-feature-pull-requests)
  now runs as written.
- Failed automation runs make less noise: review triage no longer opens an
  issue for a failure it already reports on the pull request, and
  `SDD conflicts` warns instead of failing when GitHub hasn't computed a pull
  request's mergeability yet. `docs/setup.md` explains the
  [daily AI credit budget](docs/setup.md#daily-ai-credit-budget) and how to
  raise it (#306).
- `SDD gates` keeps the result of a finished converge pass when a review fix
  repeats a repair's test, and reports a malformed final result as missing
  proof instead of crashing. A Copilot change request now counts as one of the
  two reviews after which automatic requests end; it still blocks the merge
  (#310).
- Review triage no longer opens an issue when a command is denied. It still
  comments on the pull request (#313).
- `/speckit-clarify` and `/speckit-analyze` no longer reject or garble curly
  quotes, accents and other non-ASCII text on Windows (#316).
- When a review triage round stops before it publishes anything, its pull
  request comment now names the cause and the next step: the agent reported the
  round as incomplete, the branch moved, a review thread changed, or a required
  reply is missing. The notice about a decision that triage couldn't carry out
  no longer claims that a fix is missing (#318).
- Code that only lives in another file or has another name than `plan.md` says
  no longer needs a new approval: the reason in `gates.md` is enough (#320).
- A finished converge pass stays valid when the constitution changes on `main`
  afterwards. A pull request that changes the constitution itself after its
  pass still needs a new one (#319).
- `SDD gates` no longer rejects an unchanged plan right after its approval.
  This affected repairs that cite a contract or a manual source (#323).
- Review triage accepts a CI run started on the pull request's branch as proof
  of a fix, if the run checked out exactly the head commit. Escalations that
  wait for your fix now say how to start one (#324).
- A repeat spec review no longer opens a second thread for a finding that links
  a later comment of an open thread, and doesn't report a finding again that a
  maintainer rejected while the code is unchanged (#325).
- Review triage always accepts a decision that an agent posts for a named
  person from an account with write access (#321).

## [2.0.0] - 2026-12-25

This major release needs action: read the
[upgrade notes from 1.6.0](docs/versioning.md#160-to-200) before you start.
Merge approved feature pull requests first if you can. After the upgrade,
[open ones need another approval](docs/versioning.md#open-feature-pull-requests).

### Changed

- **Action needed:** ready feature pull requests need a completed Copilot code
  review of their content to pass `SDD gates`. After two reviews, the check
  only lists what changed since the last one. A Copilot change request blocks
  until Copilot approves or a person dismisses it (#271).
- **Action needed:** the agent records what a change affects, and that
  decides [which evidence it needs](docs/process.md#evidence-by-scope). A
  small internal repair needs less, a risky change more. Open feature pull
  requests need this record too (#173).
- **Action needed:** development, the intakes and the dashboard run on Claude
  Opus 5.6, and reviews on GPT-6.2 Sol. The accounts behind them need
  [access to these models](docs/setup.md#models-per-agent).
- **Action needed:** you answer the first clarify round and decide CRITICAL
  and HIGH analyze findings. The agent
  [settles smaller follow-ups itself](docs/process.md#what-the-agent-decides-itself)
  and lists them when it asks for approval. Constitution 3.0.1 allows this
  (#294, #297).
- Copilot reviews a pull request
  [when it becomes ready](docs/setup.md#copilot-review-only-at-checkpoints),
  no longer after every push. Review triage requests another review after its
  own fixes, up to two in total (#271).
- Review triage fixes two batches of findings on its own, down from three. It
  then lists minor findings from agent reviewers as follow-ups and leaves the
  rest to a person (#299).
- A decision counts once triage's reply
  [links to it](docs/process.md#how-a-decision-reaches-its-finding). A
  `triage: reject` is final. Resolving a thread doesn't answer an escalation
  (#272, #284).
- A feature converges once: focused passes for the gaps, then one full pass.
  Fixes made later in review don't undo it, a changed design does (#235, #299).
- Clarify and analyze show all open questions in one list. Answer with the ID
  shown there, for example `@copilot P42 Q1: B` (#222).
- The pull request status shows the **Gate details** and the evidence without
  a click (#190).
- [SDD conflicts](docs/setup.md#conflict-scans-and-recovery) checks only
  affected pull requests after a push to another branch (#202).

### Removed

- **Action needed:** automatic CI recovery, with its label `sdd:ci-tracked`,
  its settings and its scripts.
- **Action needed:** the **Review decisions** comment and coded bulk replies
  (`triage: apply E12 E34 @code`). Reply `triage: <decision>` in each thread.
- The [triage sweep](docs/setup.md#copilot-code-reviews-and-the-triage-sweep)
  no longer runs every 15 minutes, scans all open pull requests or reacts to
  pull request comments. It starts triage after a Copilot review, refreshes
  `SDD gates` and continues paused sessions.
- The offline sweep replay tests, and the Python aliases `ALLOWED`, `DEFAULTS`
  and `PHASE_LABELS`. Use `SCHEMAS["sdd"]` instead.

### Added

- Analyze proposes separate issues when a plan is too large for one review:
  more than 40 tasks, four story phases or 15 tasks in a phase. You choose
  between a split, checkpoints and a smaller scope (#103).
- The preflight's `--github` option compares the
  [required checks](docs/setup.md#compare-required-ruleset-checks) in your
  live ruleset with the checked-in one (#196).
- Review triage may run `mktemp` and `node`, so it can verify more of its
  fixes.

### Fixed

- `SDD gates` no longer rejects a pull request in the merge queue because it is
  behind its base or changes the same file as an earlier entry (#295).
- Automatic continuation waits up to 20 minutes for Copilot to finish after a
  pause, instead of five (#295).
- A spec review that requests changes without an inline comment opens a review
  thread. Before, `SDD gates` could pass with nothing for triage to do (#175).
- The spec review doesn't request a Copilot review that is already requested
  or done (#271).
- Review triage no longer ends green without running when it can't find the
  `SDD gates` run it started.
- Dependabot no longer raises CI's `setup-cli` pin on its own. It must match
  `GH_AW_VERSION`. See [Upgrade gh-aw](docs/setup.md#upgrade-gh-aw) (#296).

## [1.6.0] - 2026-12-16

See the [upgrade notes from 1.5.0](docs/versioning.md#150-to-160).
Existing tasks, approvals and PRs need no migration. Automatic CI recovery
is separate from automatic continuation and stays off unless you enable it.

### Added

- The [mobile summary](docs/process.md#3-specify) on SDD pull requests
  links checks for the exact revision instead of copying results, flags
  missing or partial evidence and skips detected concurrent edits (#155, #159).
- A compact two-column **Field** and **Status** table shows **Stage**,
  **Tasks**, **Next** and **Changes** at a glance (#186, #187). Expand
  **Gate details** below the links and questions to read the full ledger.
- Optional [read-only setup and upgrade preflight](docs/setup.md#read-only-setup-and-upgrade-preflight)
  (#158). Run `python3 -I tooling/repo/doctor.py` offline to check local
  tools, workflow locks, agent settings, hooks and project checks. Disposable
  compilation and GitHub metadata checks are opt-in.
- Optional automatic CI recovery for converged SDD pull requests (#165, #167),
  off by default. After the triage sweep, a protected default-branch job
  retries failed required checks within configured limits, then asks the
  implementing agent for a bounded repair and verifies fresh CI and
  independent reviews before reporting recovery. Opting in requires a
  reviewed check policy, the `sdd:ci-tracked` label and a branch-restricted
  `sdd-ci-recovery` environment with `SDD_CI_STATE_KEY` and a separate
  Variables-read-only `SDD_CI_VARIABLES_TOKEN`.
  The shared relay needs no new permissions. See
  [setup](https://github.com/PerfectThymeTech/agentic-engineering/blob/v1.6.0/docs/setup.md#automatic-ci-recovery) and the
  [upgrade notes](https://github.com/PerfectThymeTech/agentic-engineering/blob/v1.6.0/docs/versioning.md#automatic-ci-recovery).

### Changed

- [SDD triage sweeps](https://github.com/PerfectThymeTech/agentic-engineering/blob/v1.6.0/docs/setup.md#reading-sweep-results) group repeated
  activity before allocating runners, exclude synthetic merge-queue completions
  and skip discovery for known PRs. Recovery waits no longer replace native
  review waits. A verified early review ends the wait, and continuation
  checks again whether Copilot has finished after reading comments (#170, #172).
  [Upgrade the workflows, helpers and lint configuration together](docs/setup.md#automatic-continuation).
  The [offline replay](https://github.com/PerfectThymeTech/agentic-engineering/blob/v1.6.0/docs/setup.md#offline-sweep-replay) used 36 instead
  of 55 jobs but created 47 instead of 48 runs; live queue latency wasn't measured.
- `/speckit-tasks` uses project checks to group dependent edits in one
  push and describe how to verify it. Tests go first within that task
  unless a bug reproducer or an explicit requirement calls for a separate
  failing step. `/speckit-analyze` checks each planned push for missing
  dependencies and verification gaps without running discovered commands.
  Existing task lists need no migration (#156, #157).
- Review triage separates local results in the base-restored workspace
  from linked Harness, Project and SDD gates results for the starting
  revision (#154, #161). Summaries distinguish a head checkout from a merge or
  unknown checkout and mark pre-fix results after a push. One refreshed
  **Review decisions** comment lets maintainers name escalations with a
  single-use code. Triage links each decision to its original thread.
  Blocked fixes get a handoff on the same branch; reply `triage: apply`
  there after the fix lands. See [review triage](docs/process.md#automated-review-triage).

### Fixed

- An early sweep now arranges a [bounded recheck](docs/setup.md#automatic-continuation)
  for an eligible paused Copilot session instead of relying on the next CI
  result or scheduled sweep (#164, #166). Upgrade both workflows and the matching
  `tooling/ci/` helpers together on the default branch, including
  `triage_decisions.py` for grouped review decisions.
- New SDD PRs use `feat(scope): description` or `fix(scope): description`,
  start with `Closes #N` and keep a marked `Refs #N` after any Copilot
  suffix (#142, #159). Refresh preserves custom titles, notes and checklists.
  Older status-only PRs get a preview, not a migration. GitHub can still
  append [squash commit trailers](docs/process.md#9-merge); no merge
  settings or requirements change.
- `/speckit-tasks` and `/speckit-converge` now direct implementation
  evidence outside `tasks.md`. `/speckit-analyze` flags instructions such
  as “record the result beside this task” before approval. For previously
  approved tasks, `/speckit-implement` and the shared Copilot instructions
  redirect evidence without changing the approved wording (#160, #162).

## [1.5.0] - 2026-12-14

### Changed

- Develop with GPT-6.3 Astra, review with Claude (#143, #144). The
  `sdd-developer` and `idea-assessor` profiles and both intake assignments
  now select `gpt-6.3-astra`. Choose **High** in the Assign dialog or
  comment picker; automated assignments still use the model's default effort.
  Spec review, strong-tier triage, the intakes, the dashboard, and threat
  detection use `claude-opus-5.5?effort=high`. Simple triage rounds use
  `claude-sonnet-5.5?effort=medium` with Opus High for detection. GitHub's
  Copilot code review is unchanged. Harness tests check that the settings
  match the documentation and that development and review use different
  model families. Budget roughly twice the AI credits per feature or more.
  Check model access and costs in the [upgrade notes](docs/versioning.md#140-to-150).

### Fixed

- Review triage's denial notice was never posted: GitHub refused the
  `denied` job's comment with HTTP 403 "Resource not accessible by
  integration", because a comment on a pull request needs
  `pull-requests: write`, also through the issues endpoint, and the job had
  only `issues: write` (#148, #151). The job now has `pull-requests: write`, and
  `notify.py denied` reports a refused comment with its method, path, HTTP
  status, GitHub's reason, the token permissions the endpoint accepts, and
  the request ID, never the comment or a token. Shell built-ins and file or
  text utilities (`cd`, `rm`, `sed`, …), which the CLI names when it denies
  a compound command, no longer get a notice that suggests allowing them;
  the job log still lists them, and they can't push a real project check
  out of the scan, whose cap rises from 10 to 50.

## [1.4.0] - 2026-12-13

### Added

- Review triage tells you what it was denied. Its agent runs unattended, so
  the Copilot CLI denies every shell command outside `tools.bash`, and every
  URL. A step in the agent job now scans the log for the CLI's denials, and
  a new `denied` job (after threat detection) posts one 🔔 that names the fix
  for each command or host, once per pull request (`notify.py denied`). It
  points `curl` and `wget` to `web-fetch`, and explains that `gh` has no token
  in the sandbox. It needs Copilot CLI 1.0.115 or later, which gh-aw v1.4.8
  pins: 1.0.103 didn't name what it denied (#139).

### Changed

- The agentic workflows are compiled with gh-aw v1.4.8, its current stable
  release (1.4.4 was a prerelease): Copilot CLI 1.0.115, firewall 0.29.23,
  MCP gateway 0.5.17. `GH_AW_VERSION` in `ci.yml` now matches the `setup-cli`
  pin that #110 bumped. None of the breaking changes from 1.4.5 to 1.4.8
  affect the template's workflows. gh-aw's `conclusion` jobs now queue per
  workflow (`queue: max`) instead of per pull request (#139).

### Fixed

- Review triage couldn't run an adopter's project checks in another language
  than Python, so it escalated fixes it could have verified and pushed, and
  nothing said why (#131, #139). The template allows only `git`, `python3`,
  and `python` in `tools.bash`. Now:
  - `sdd-review-triage.md` explains at `bash:` that the CLI matches the
    command name only (`"pwsh:*"` allows any `pwsh` command, no more than
    `python3:*` already does), and at `network:` how to allow package
    registries and external sources, with a commented `web-fetch:` example.
  - The triager profile runs the commands in the `Project checks` job, never
    works around a denied command, and uses `web_fetch` rather than `curl`
    for external sources, treating fetched pages as untrusted.
  - `docs/setup.md` has a new section, *Let review triage run your checks and
    read sources*; step 6 of *Use this baseline in a new repository* and the
    upgrade notes point to it.

## [1.3.0] - 2026-12-13

### Added

- Project stages in the vision (`docs/vision.md`): **Explore → Design →
  Prove → Scale** (scoping, architecture, MVP, production-grade system).
  The two connected loops run in every stage, and the stages give them
  direction: the technical user and the customer decide each move together,
  stages are never skipped, a project can go back to an earlier one, and
  the vision recommends one GitHub milestone per stage. Both diagrams gain
  a stage band above the loops. Documentation only (#113).

### Changed

- One source for the agents' rules: the `sdd-developer` and `idea-assessor`
  rules now live only in the *SDD agents' rules* section of
  `.github/copilot-instructions.md`, which every Copilot cloud agent session
  gets in its prompt. `@copilot` follow-ups and automatic continuations run
  without the custom agent, so the rules used to exist twice, in the
  profiles and in the *Every agent session* section, and could drift. The
  profiles keep their front matter (the Assign dialog is unchanged) and
  point to their part; the automatic continuation's comment names it. The
  section opens with a scope guard for Copilot code review and the agentic
  workflows, which load the same file. It sits between
  `<!-- sdd-agents:start -->` and `<!-- sdd-agents:end -->`, so a template
  upgrade replaces it as one block. `Harness checks` runs a drift check
  (`tooling/tests/test_agent_rules.py`): the markers, thin profiles, the key
  rules in the section, and no second copy in another profile or
  instructions file or elsewhere in `copilot-instructions.md` (#118).
- The session time budget no longer depends on the agent remembering to run
  `gates.py budget`: a first session on throwaway #128 skipped it before its
  clarify round. The `agentic` extension (1.4.0) declares a `post_tool_use`
  runtime event, which *Spec Kit sync* writes into
  `.github/hooks/speckit.json` as a Copilot `postToolUse` hook. After every
  tool call it runs `gates.py budget --format hook` (the new
  `speckit.agentic.budget` command): under the 12-minute reserve it adds a
  stop notice to the tool's result, once per minute left, and after each
  push it adds the minutes left. It prints nothing without
  `SDD_SESSION_START` and never fails a tool call. The explicit checks in the
  loops stay (#130).
- The budget hook is confirmed in cloud agent sessions (throwaway #136):
  the push's result carries the minutes left. The cloud agent passes the
  push tool to hooks as `engine-tools-report_progress`, so on throwaway
  #133 the exact `report_progress` match missed it; any tool whose name
  ends in `report_progress` now counts as a push. Each hook run also
  appends one line (time, tool name, working directory, where the session
  start came from; no other payload content) to the gitignored
  `.specify/extensions/agentic/.runtime/budget-hook.log`, kept to the last
  200 lines, so you can check how it ran. A second setup step copies the
  session start to `.specify/extensions/agentic/.runtime/session-start` and
  `/tmp/sdd-session-start`, which `gates.py budget` reads when a hook
  doesn't inherit `SDD_SESSION_START` (#135, #137;
  [time budget](docs/setup.md#session-time-limit-and-budget)).
- The rule to merge the default branch now handles the cloud agent's
  shallow clone (depth 2), where `git merge origin/main` failed with
  "refusing to merge unrelated histories": unshallow first, and never merge
  unrelated histories (#118).
- The agents create the pipeline's artifacts without asking and stop only at
  the human gates. The rules now say the repository explicitly requests
  every Spec Kit and assessment file by path: live `@copilot` follow-ups
  without the custom agent (on Auto) had stopped before planning to ask for a
  request naming `plan.md` and `tasks.md`, because a cloud agent session
  writes new Markdown files only on an explicit request (#118).
- Review triage runs each round on one of two models, chosen by fixed,
  tested rules before the agent starts: up to 3 short Copilot code review
  threads without replies, in round 1 or 2, with nothing security-relevant,
  run on the cheap tier (`gpt-6.1-terra` at medium effort, about half the
  price per token). Everything else stays on `gpt-6.2-sol` at high effort:
  a person's `triage:` reply (a decision or `triage: explain`), round 3 and
  later, a thread a person or the spec-conformance review started, and any
  thread on the harness, CI, agent instructions, repository settings, or a
  dependency manifest, or about security. Threat detection always uses the
  strong model. The run's summary page and the round summary comment's last
  line name the tier and why (#121;
  [setup](docs/setup.md#review-triage-model-tiers)).
- The `lock` job now writes the round's thread snapshot right after taking
  the lock (it moved from the agent job) and runs before gh-aw's activation
  job. When no thread needs action any more, for example because a person
  resolved it after the pre-check, the agent doesn't run (such a round cost
  13 to 21 AIC). The `finish` job also runs when the `lock` job failed or
  was cancelled, so the `sdd:review-triage` label doesn't stay behind.
  **Re-run failed jobs** on a triage run now publishes nothing and fails,
  because it would reuse the earlier attempt's snapshot and tier (also when
  only threat detection or publishing failed); add `sdd:re-triage` or use
  **Re-run all jobs** (#121).
- The docs that list the answers to an escalated review thread now name all
  four: `triage: apply`, `triage: reject <reason>`, `triage: <instructions>`,
  and `triage: explain <question>`. `docs/devices.md`'s *Answer questions
  while away from your desk* recipe shows them, and says an explanation
  leaves the thread open until a decision follows (#132).
- CI's `github/gh-aw/actions/setup-cli` pin is v1.4.8 (Dependabot, #110). It
  still installs the gh-aw CLI named in `GH_AW_VERSION` (v1.4.4), which the
  lock files are compiled with, so they're unchanged.

## [1.2.1] - 2026-12-11

### Fixed

- A `triage: apply` or `triage: <instructions>` decision in an escalated
  thread that was already resolved (Copilot code review resolves its own
  outdated threads, or a person selected **Resolve**) passed `SDD gates`
  but was never carried out, because triage skipped resolved threads
  (#109). Triage's pre-check, its thread snapshot, the triage sweep, and
  `SDD gates` now share one rule (`awaited_decision` in
  `tooling/ci/triage_sweep.py`): a person's newest `triage:` reply waits for
  triage until a triage reply follows it, in resolved threads too, except a
  `triage: reject`, which resolving already carried out. Triage carries the
  decision out and replies without resolving the thread again; until then
  the thread blocks the merge. You no longer need to **Unresolve** it first.
- A person's `triage:` decision posted before triage's first reply in a
  thread was ignored by the thread snapshot and the pre-check, so triage
  decided the thread itself (and escalated it at the round limit) (#112).
  It now counts at any round, as it already did in the triage sweep.
- `check_action_pins.py` missed an anchored or tagged flow mapping, such as
  `- &checkout {"uses": "actions/checkout@main"}`: the anchor put the
  scanner into plain-scalar mode, which hid the quoted `uses` key (#112).
  Anchors and tags (including verbatim tags) now count as node properties,
  so such a step fails `Harness checks` like any other flow mapping.
- Without `GH_AW_AGENT_TOKEN`, review triage pushes with `GITHUB_TOKEN`, and
  in a private repository that push starts no runs, which left the head
  without `CI` (#112). The finish job now dispatches `CI` on the pushed
  commit when the push started no pull request runs (`SDD gates` was
  already dispatched then), and posts one 🔔 per commit asking for a push or
  a reopen, since the merge box counts only the pull request's own runs,
  and for the secret.

## [1.2.0] - 2026-12-10

### Added

- Automatic continuation (`SDD_AUTO_CONTINUE=on`, off by default): when a
  Copilot session ends with implement or converge work left, the triage
  sweep posts one `@copilot continue` with `GH_AW_AGENT_TOKEN`, so the next
  session starts by itself (`tooling/ci/auto_continue.py`). Up to 8 sessions
  per approval; the ticked tasks or converge passes must rise between
  relays; it never relays while a human gate or questions are open; it stops
  with one 🔔 at the cap, on a stall, or when Copilot doesn't start. The
  status block shows 🔁 **Continues automatically**, or ⏹️ when it stopped,
  from the sweep's own decision (`SDD gates` now has `actions: read` to read
  Copilot's runs; the sweep job has `issues: read` for the stop notice). `setup-repo.sh` sets the
  variable (`SDD_AUTO_CONTINUE=on` to turn it on).

- `gates.py progress` (tasks done and total, the next open task, and this
  session's scope) and `gates.py budget` (minutes left in a cloud agent
  session on GitHub Actions; it exits non-zero under a 12-minute reserve).
  `copilot-setup-steps.yml` records the session start in
  `SDD_SESSION_START`, and Copilot sets the limit in
  `COPILOT_AGENT_TIMEOUT_MIN`. The status block shows the task count, and
  ⏸️ **Paused** while a session has stopped with agent work left.

### Changed

- Implementation runs in bounded, pushed steps (`agentic-sdd` preset and
  `agentic` extension 1.3.1). One commit per task, with the task ticked in
  `tasks.md`, pushed right away (`report_progress` in a cloud session). One
  session takes one `tasks.md` phase, at most 10 of its tasks, and checks the
  time budget before each task; the clarify, analyze, and converge loops
  check it before each round or pass. When the scope or the budget is used
  up, the session pauses cleanly (merges `main`, logs `paused ...`, pushes,
  refreshes the status block), and `@copilot continue` starts the next one.
  The rules for every session (`.github/copilot-instructions.md`) and the
  `sdd-developer` profile say the same for revision and follow-up sessions,
  so a time limit loses at most the step in progress.

### Fixed

- Copilot cloud agent sessions on GitHub Actions get the full 59 minutes:
  `copilot-setup-steps.yml` set `timeout-minutes: 15`, and Copilot applies
  that value to the whole session, setup included, so longer `@copilot`
  revisions were cancelled after 15 minutes with their unpushed work lost
  (#101). The job comment and `docs/setup.md` now say that it limits the
  whole session and that 59 is the maximum.

## [1.1.1] - 2026-12-09

### Fixed

- Review triage tells people when threat detection diverted its patch: gh-aw
  then opens a `[review]` pull request into the branch instead of pushing,
  while triage's replies still say `Applied in`. A 🔔 names that pull request
  once (`notify.py diverted`).
- *Spec Kit sync* run by hand on a branch other than the default commits the
  regenerated files to that branch, like a push, instead of opening a pull
  request into it. On the default branch it still opens an upgrade pull
  request.
- The triage sweep starts a run that waits for Copilot's review when a review
  request started none: GitHub doesn't run pull request workflows while a pull
  request still counts as conflicted, for example right after a push that
  resolves the conflict. Waiting runs are named after the pull request
  (`SDD triage sweep: wait for PR #N`); dispatched runs never start another.
- The triage sweep no longer starts review triage twice for one pull request
  when two sweeps run back to back: after a dispatch it holds the pull
  request's slot until GitHub lists the new run (up to 30 seconds), so the
  next sweep sees it. Two runs 9 seconds apart cost #99 about 30 AI credits.

## [1.1.0] - 2026-12-09

### Added

- *SDD conflicts* asks once per change to update a pull request that still
  runs an older copy of the review automation (review triage, the
  spec-conformance review, the triage sweep), and suggests
  `@copilot merge main into this branch` while a Copilot session works on it.
  Pull request events run those workflows from the pull request's merge
  commit, which GitHub doesn't reliably rebuild when `main` moves (#63).
- The repository instructions carry the agents' essential rules (resume with
  `/speckit-agentic-start`, reopen gates with `gates.py set` when an approved
  design changes, push after each phase, keep the branch mergeable, finish
  with **How to continue**, and the assessor's write scope and evidence
  rules). `@copilot` follow-up sessions run without the custom agent, even
  when the task started with one, and keep only the task's model and effort
  (verified on #81).
- `SDD_INTAKE_ASSIGN` repository variable (`auto` by default, or `manual`).
  With `manual`, the SDD and Assess intakes run their checks as before but
  don't assign Copilot: they post a 🔔 asking a maintainer to assign it from
  the issue's dialog with the agent, Claude Opus 5.5, and High, because only
  the dialog sets the effort. `tooling/repo/setup-repo.sh` sets the variable.
- How to run the cloud agent at high effort, verified in the UI: start a
  feature from the issue's **Assign** → **Copilot** dialog (`sdd-developer`,
  Claude Opus 5.5, High or Extra High) instead of `sdd:ready`, and approve
  implementation with `@copilot approve` after choosing Claude Opus 5.5 and
  High in the comment box's model picker. The approval's 🔔 notification
  says so. The `sdd:ready` intake runs at the model's default effort, because
  GitHub ignores the effort an API assignment asks for.

- Clarify asks about visual output: when a feature produces diagrams, UI, or
  other visual output, the `agentic-sdd` preset's clarify loop (1.1.0) asks at
  least one question about its structure, layout, and what a reader should
  see at a glance, and that question can't be deferred. The *Feature request
  (SDD)* form has an optional *Expected visuals or UX* field (also in the
  feature issue an accepted assessment opens), which clarify asks you to
  confirm. In #61 the first diagrams missed the intended reading (two
  connected cycles) because clarify never asked.
- `triage: explain <question>`: a maintainer can ask review triage for more
  detail on an escalated thread before deciding. Triage answers in the thread
  (what each option means and does, manual steps, extra review or Copilot
  rounds, cost, and risk, with evidence) and changes nothing else: no files,
  no push, no resolve. The thread stays escalated with `sdd:needs-input`. An
  explanation isn't a round, so it also works after the round limit. Each
  `triage:` reply starts one triage run instead of two: the workflow no longer
  listens to `pull_request_review_comment`, because a reply in a thread also
  submits a review made of only that reply, and that review event starts the
  run.
- A tag ruleset (`tooling/repo/rulesets/tags.json`): only repository admins
  create, move, or delete tags.
- Immutable releases, Adaptive Copilot code review effort, and CodeQL's
  extended query suite, applied by `setup-repo.sh`.
- The repository requires actions pinned to full-length commit SHAs
  (`sha_pinning_required`); all actions stay allowed.
- Reasoning effort per agentic workflow: `high` for the spec review and
  triage, `low` for the intakes and the dashboard.
- A 3-day Dependabot `cooldown` for action updates.
- A manual step for code review limits (no API).
- Template history handling: a repository created from the template removes
  the template's own `specs/NNN-*` and `.specify/assessments/NNN-*`
  directories (setup docs), `setup-repo.sh` warns about any that remain, and
  template upgrades never copy them.

### Changed

- Implementation (`sdd-developer`) and assessment (`idea-assessor`) run on
  **Claude Opus 5.5** (`claude-opus-5.5`, was `claude-sonnet-5.5`), with
  `reasoning-effort: high` in both intakes' `assign-to-agent`. Verified live:
  the model applies to intake sessions and to the `@copilot` comment sessions
  that join their task, but GitHub ignores the effort for now and runs
  medium; pick High in the assign dialog or the comment model picker to get
  it. `docs/setup.md` shows how to check a session's model and effort, and
  notes the higher credit cost.
### Fixed

- Review triage pushes its validated fixes with `GH_AW_AGENT_TOKEN`, so the
  push starts the pull request's checks like a person's push and the merge
  box counts them. Pushes with `GITHUB_TOKEN` started runs that GitHub could
  hold for approval until they expired, which left the pull request blocked.
  Only the push uses the token; triage's replies and labels still come from
  `github-actions[bot]`. Without the secret it falls back to `GITHUB_TOKEN`,
  and a 🔔 asks a maintainer to approve runs still held for triage's push.
  The finish job no longer dispatches CI, whose dispatched runs never counted.
- `tooling/ci/check_action_pins.py` also checks quoted `uses` keys
  (`- "uses": ...`) and fails on `uses` keys it can't parse, such as flow
  mappings (`- {uses: ...}`) and keys spelled with YAML escapes, instead of
  letting them pass unchecked (#79, ported from PerfectThymeTech/allegro@187965b).
  `uses:` text in YAML comments and block scalars such as `run: |` scripts
  isn't a key and doesn't fail the check.
- An escalated review thread no longer counts as decided when someone
  resolves it without a decision. Copilot code review resolves its own
  threads once a push makes them outdated, which let #88's escalated thread
  pass `SDD gates` without a person's `triage:` reply. `SDD gates` now keeps
  counting such a thread as unresolved and escalated until a person decides
  it, and the triage sweep reruns `SDD gates` when `sdd:needs-input` is
  missing. (The workflows' token can't unresolve threads that someone else
  resolved.) `SDD gates` also counts an open thread as escalated when
  triage's latest outcome in it is an escalation and no person decided since,
  reading every comment: a plain reply after an escalation used to hide it.
- A converge answer that changes scope reopens clarify, plan, tasks,
  analyze, approval, implement, and converge, and goes back through
  `/speckit-agentic-start`, instead of continuing under the approval that
  predates the change (#76). When tasks change while analysis is in progress
  or after it passed, open analyze questions are marked superseded and the
  ledger waits on the agent again, so nobody is asked about the old task list
  (#77). `agentic-sdd` preset 1.2.0.
- *Assessment outcome* stops with a clear message for an assessment pull
  request from a fork, whose run has a read-only token, and points to the
  `workflow_dispatch` re-run that applies the verdict (#78). It still uses
  `pull_request`, not `pull_request_target`.

- `SDD gates` runs its scripts (`tooling/ci`) from the default branch, so a
  harness fix reaches every open pull request at once instead of after its
  branch is updated; the ledger, specs, and `gates.py` still come from the
  pull request. A pull request that changes `tooling/ci` runs the copy in its
  merge commit, which also holds the workflow file that runs, and the merge
  queue runs the queued commit's.

- The triage sweep also starts triage for a person's `triage:` reply that no
  triage reply followed. The reply's own run uses the triage workflow from the
  pull request's merge commit, so on #63, which was behind `main`, an older
  pre-check skipped it while `main` no longer listened to the review comment
  event it counted on, and the decision was dropped. The sweep also runs when
  an `SDD review triage` run completes, and it waits while one is still going.
- At the round limit, review triage still carries out a maintainer's decision
  in full (`triage: apply` commits and pushes the fix, `triage: reject`
  resolves, `triage: <instructions>`), instead of escalating it again with
  "resolve manually" (#40, #58). The thread snapshot names each thread's
  `decision` and whether `round_limit_reached`. `triage: apply` on a thread
  whose finding a commit already addressed differently resolves it.
- Review triage's last job stops rerunning `SDD gates` when the pull request's
  head moves during its loop, so it no longer cancels the new head's runs
  (#52).
- The triage sweep's review waiter sweeps also when its 10-minute wait ends,
  so a Copilot review that finished before the waiter started still gets
  triaged (#59).
- *Spec Kit sync* no longer runs on merge queue branches
  (`gh-readonly-queue/**`).
- The triage sweep starts triage after a Copilot review again (#56). Its
  `pull_request_target` runs ended as *startup_failure*, because GitHub's
  default policy blocks the event on public repositories since 2026-12-02,
  and the sweeps from `Running Copilot Code Review` completions were held as
  *action_required*. Both triggers are gone: pushes, `ready_for_review`, and
  reopening are covered by the `CI` and `SDD gates` completions, and when a
  Copilot review is requested, a new `wait` job polls for up to 10 minutes
  and sweeps the pull request as soon as the review lands. Review requests
  aren't held, because GitHub attributes them to a person.
- Approval can't be skipped: while a feature's ledger says `approved`,
  `SDD gates` fails when `spec.md` or `plan.md` changed (including being
  added or deleted), or an existing task was removed or reworded, since the
  commit that recorded the approval. The fix reopens analyze, approval,
  implement, and converge.
  Ticking and adding tasks don't count. In the merge queue, where a squash
  commit replaces the history, the approval comes from the pull request's
  head. Before, an agent could change requirements after approval and leave
  the ledger approved (#39). Review triage records evidence outside those
  files after approval.
- The spec-conformance review submits **Comment** reviews only, with its
  verdict in the body and the `sdd:spec-*` label. With code review limits on,
  GitHub refused its **Request changes** review from `github-actions[bot]`,
  and the whole review, inline comments included, was lost (#39). Code
  review limits are now an optional manual step; the harness works with or
  without them.
- A feature pull request that conflicts with `main` no longer stalls
  silently. GitHub runs no pull request checks on a conflicted pull request,
  so:
  - the `sdd-developer` agent merges `main` into its branch when it resumes
    and before it ends a session (agentic extension 1.2.0);
  - the new **SDD conflicts** workflow mentions the requester and the
    maintainers once per head commit.

  The agent also ends every session with a clean working tree and a current
  status block.
- The pull request's status block no longer goes stale when an agent session
  skips `/speckit-agentic-pr`: `SDD gates` rewrites the text between the
  `sdd-status` markers from the ledger on every run
  (`tooling/ci/status_block.py`). The agent also refreshes the Summary
  instead of leaving it at an earlier stage.
- Copilot's finished draft no longer waits silently: once its ledger passes
  every gate, `SDD gates` mentions the requester and the maintainers to
  select **Ready for review**, which a cloud agent session can't do.
- Copilot code reviews of larger pull requests are no longer lost: the
  Adaptive review effort gets a *Maximum review effort* of **Balanced** (a
  manual step; there's no API). Unlimited Adaptive picked Max, and a
  30-minute Max review failed to post with `401 credential expired`.
- Review triage applies fixes in features that change the harness: in a
  feature PR, it may edit a shared file (`tooling/`, `.github/`, `.specify/`,
  the constitution) when the feature's approved `plan.md` or `tasks.md` names
  it. Before, it escalated every such finding (all 7 on #40). Fixes to
  `.github/workflows/` files, which triage's token can't push, are escalated
  with the patch and how to ask Copilot to commit it.
- A pull request no longer stays blocked after triage resolves its last
  thread without a push. The merge box ignores dispatched `SDD gates` runs, so
  triage's last job now reruns the pull request's own runs on the head that
  failed or were cancelled.
- **SDD conflicts** can post its notices: it now has `pull-requests: write`
  (commenting on a pull request needs it), skips drafts, and keeps scanning
  when one comment is refused. Before, its runs failed on draft #2 and posted
  nothing.
- A triage round whose push or replies were rejected (for example, because
  Copilot pushed to the branch during the round) no longer fails silently:
  the last job comments and points to `sdd:re-triage`. Its `SDD gates`
  reruns wait for active runs first (a rerun would cancel them) and try each
  run at most once.
- At the 3-round limit, triage still carries out a person's decision that
  needs no code change (`triage: reject`, or `triage: apply` for a fix that
  already landed) instead of escalating it again.

## [1.0.0] - 2026-12-07

The first release of the agentic engineering baseline: GitHub issues become
merged pull requests through Spec-Driven Development, with GitHub Copilot
agents doing the work and people making every decision from any device.

### Added

- **Spec-Driven Development with Spec Kit.** The `agentic-sdd` preset and the
  `agentic` extension (`tooling/speckit/`) customize specify, clarify, plan,
  tasks, analyze, implement, and converge without forking the core commands.
  Each feature owns `specs/<NNN>-<slug>/` with a gate ledger (`gates.md`), so
  `/speckit-agentic-start <issue>` resumes it from any session. The *Spec Kit
  sync* workflow upgrades Spec Kit.
- **Human gates that repeat until clean.** Clarify asks questions round after
  round until a fresh scan finds nothing; analyze turns every finding into a
  question and runs again until no findings remain; an explicit approval
  starts implementation. Cloud agent sessions post their questions on the pull
  request, and people answer with one comment such as `@copilot Q1: B`.
- **Idea assessment** with Spec Kit's `assess` extension: an *Idea assessment*
  issue, the `idea-assessor` agent, and a human-accepted `go`, `kill`, or
  parked verdict. The *Assessment outcome* workflow opens a feature request on
  `go`.
- **Custom agents:** `sdd-developer`, `spec-reviewer`, `review-triager`, and
  `idea-assessor`.
- **GitHub Agentic Workflows** (gh-aw v1.4.4) on your own Copilot license: SDD
  intake, Assess intake, SDD spec-conformance review, SDD review triage, and
  the SDD daily dashboard. Read-only agents write through safe outputs, behind
  the `AGENTIC_WORKFLOWS` kill switch, with repository or organization secrets.
- **Review triage** applies, rejects, or escalates every review thread from
  Copilot code review and the spec-conformance review, with a three-round
  limit. People answer escalations with `triage: apply`,
  `triage: reject <reason>`, or `triage: <instructions>`. The *SDD triage
  sweep* starts triage for Copilot code reviews.
- **Deterministic checks:** `SDD gates` (one feature per pull request, the
  ledger, review threads, phase labels), `Harness checks` (tests, ShellCheck,
  actionlint, SHA-pinned actions, fresh gh-aw lock files), and
  `Project checks`.
- **Merge queue and auto-merge.** The required checks also run on
  `merge_group`; a maintainer selects *Merge when ready*, also from GitHub
  Mobile. Agents never merge, enable auto-merge, or enqueue. Agent Merge is
  documented.
- **Notifications:** one @mention for the requester and the maintainers when
  work starts waiting on them, and review requests when a pull request is
  ready.
- **A model per agent:** `claude-sonnet-5.5` for the developer and the
  assessor, `gpt-6.2-sol` for the spec review and triage (a different family
  than the developer), and `claude-haiku-5.5` for the intakes and the
  dashboard.
- **Public repository guards:** the intakes act only on maintainer-written
  issues and lock the conversation; gh-aw integrity filtering trusts only
  first-party bots; fork pull requests never run the agents; triage reads only
  trusted review comments and acts only on write-access decisions;
  `CODEOWNERS`, approval for outside contributors' runs, secret scanning with
  push protection, CodeQL, and private vulnerability reporting.
- **Repository setup:** `tooling/repo/setup-repo.sh` (labels, merge settings,
  the default-branch ruleset with the merge queue, Discussions, security
  settings) and `tooling/repo/enable-agentic-workflows.sh`.
- **Documentation:** the [process](docs/process.md),
  [any-device guide](docs/devices.md), [setup](docs/setup.md),
  [idea assessment](docs/assessment.md), [research](docs/research.md),
  [diagrams](docs/diagrams/), and [versioning](docs/versioning.md). Outside
  ideas and questions go to Discussions (*Ideas* and *Q&A*); `CONTRIBUTING.md`,
  `SECURITY.md`, and the MIT license.

[Unreleased]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.12.1...HEAD
[2.12.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.12.0...v2.12.1
[2.12.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.11.0...v2.12.0
[2.11.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.10.0...v2.11.0
[2.10.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.9.1...v2.10.0
[2.9.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.9.0...v2.9.1
[2.9.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.8.0...v2.9.0
[2.8.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.7.0...v2.8.0
[2.7.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.6.1...v2.7.0
[2.6.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.6.0...v2.6.1
[2.6.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.5.0...v2.6.0
[2.5.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.4.0...v2.5.0
[2.4.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.3.3...v2.4.0
[2.3.3]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.3.2...v2.3.3
[2.3.2]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.3.1...v2.3.2
[2.3.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.3.0...v2.3.1
[2.3.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.2.1...v2.3.0
[2.2.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.2.0...v2.2.1
[2.2.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.0.1...v2.1.0
[2.0.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.6.0...v2.0.0
[1.6.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.2.1...v1.3.0
[1.2.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.1.1...v1.2.0
[1.1.1]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/PerfectThymeTech/agentic-engineering/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/PerfectThymeTech/agentic-engineering/releases/tag/v1.0.0
