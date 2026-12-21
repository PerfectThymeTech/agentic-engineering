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
fixed = {"V0": 3, "V1": 7, "V2": 6, "V3": 5, "V4": 6}
assert sum(fixed.values()) == 27 and 120 - 27 == 93
assert 93 - 60 == 33
print("caps consistent")
PY
```

## 5. Review coverage (SC-004)

After the review: `review/report.md` names the design commit and #257's
merged commit, lists both model families, and has a verdict for each of
R1–R9 in [contracts/review.md](contracts/review.md).

## 6. Non-claims (SC-006)

```bash
grep -rniE 'verified|recovered|resume #185' "$D" --include='*.md'
```

Expected: each hit is a negation or a condition ("unverified", "never
treated as recovery").
