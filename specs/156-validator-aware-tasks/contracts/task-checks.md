# Task and analysis contract

Keep `- [ ] T### [P] [USn] description` with the same optional labels.
Checks may be inline or indented detail, not another checkbox. For example,
if the project documents `make diagrams` as its index validator:

```text
- [ ] T012 [US1] Add docs/flow.svg and link it from docs/index.md.
  Check: `make diagrams` reports no unindexed diagrams.
```

The example command is not a default. Equivalently specific ordinary prose
or an unambiguous shared check in an older plan is valid. With no applicable
command, name what to inspect and what must be true.

If T012 adds only the file and T013 supplies the required index entry,
the existing analysis report must identify T012 and T013, point to the
validator's requirement, explain why T012 fails and propose moving the
entry into T012. The human decides the remediation before edits. Keep
existing IDs stable and preserve the analysis and approval reset rules.
