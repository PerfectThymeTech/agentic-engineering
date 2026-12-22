# Quickstart: checking this design

Read-only checks a reviewer can run from the repository root on this
branch. They check the documents; they verify no stage. Nothing here
dispatches, locks or reads #185's private data.

## 1. Ledger and markers

```bash
D=specs/258-locked-stage-verification
python3 .specify/extensions/agentic/scripts/python/gates.py status --feature-dir "$D"
grep -rn '\[NEEDS CLARIFICATION:' "$D" --include='*.md' --exclude=quickstart.md || echo "no markers"
```

Expected: the ledger shows the current gate; `no markers`.

## 2. Privacy scan (SC-005, R7)

```bash
grep -rnE '\b[0-9]{9,}\b' "$D" --include='*.md' --exclude=quickstart.md \
  | grep -vE '50268672513|50267688441|issuecomment-' || echo "no long IDs"
grep -rniE 'ghp_|github_pat_|token:' "$D" --include='*.md' --exclude=quickstart.md \
  || echo "no credentials"
```

Expected: `no long IDs` and `no credentials`. The two historical run
numbers of set H and the public link to the #185 hold comment are excluded
because they are public citations, not evidence. No event or actor IDs,
logins or credentials appear.

## 3. Effects match (SC-003)

Compare the FR-009 list in [spec.md](spec.md) with the `effects permitted`
line in [contracts/authorization.md](contracts/authorization.md). Expected:
the same items in the same order.

## 4. Cap arithmetic (R6)

```bash
python3 - <<'PY'
fixed = {"V0": 3, "V1": 9, "V2": 7, "V3": 10, "V4": 11}
assert sum(fixed.values()) == 40 and 120 - 40 == 80
assert 80 - 60 == 20
print("caps consistent")
PY
```

## 5. Review coverage (SC-004)

After the review: `review/report.md` names the design commit and #257's
merged commit, lists both model families, and has a verdict for each of
R1–R9 in [contracts/review.md](contracts/review.md).

## 6. Fixture catalog completeness (Q15)

Check by reading that [contracts/fixtures.md](contracts/fixtures.md) has at
least one fixture for each case of SC-002, US2 AC1–AC3, US4 AC1–AC2, each
FR-015 unsupported case, each FR-011 foreign-event rule, the `opening
unverified` path, each FR-009a condition including overlap coverage, the
`overlap coverage uncertain` refusal distinct from a later `unexpected
write`, and
each FR-012a post-run outcome. Expected: every case maps to a fixture ID. Executing the
catalog belongs to the verification-round feature.

```bash
grep -cE '^\| F[0-9]+ ' "$D/contracts/fixtures.md"
```

Expected: 47.

## 7. Non-claims (SC-006)

```bash
grep -rniE 'verified|recovered|resume #185' "$D" --include='*.md'
```

Expected: each hit is a negation or a condition ("unverified", "never
treated as recovery").
