# Quickstart: check the synthetic sample catalog

Run these checks from the repository root in Bash. They only read the file.

```bash
catalog=specs/280-checkpoint-review-pilot/sample-catalog.md
```

| Requirement | Check | Expected output |
| --- | --- | --- |
| FR-001 | `grep -oE '^\| SYN-[0-9]{3} \| [^\|]+' "$catalog"` | Exactly three lines: SYN-001, SYN-002 and SYN-003, each with a name |
| FR-002 | `grep '^Total records:' "$catalog"` | `Total records: 3`, the same number as the lines from FR-001 |
| FR-003 | `sed -n 3p "$catalog"` | A first paragraph that contains `synthetic test data` |

Before T001 adds the catalog, every check fails because the file doesn't exist.
