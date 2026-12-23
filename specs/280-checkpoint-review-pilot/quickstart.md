# Quickstart: check the synthetic sample catalog

Run this block from the repository root in Bash. It only reads the catalog
and exits nonzero if any check fails.

```bash
(
  set -o pipefail
  catalog=specs/280-checkpoint-review-pilot/sample-catalog.md
  rows=$(sed -En '/^\| ID \| Name \|$/,/^([[:space:]]*$|Total records:)/p' "$catalog" |
    sed -E '1,2d; /^([[:space:]]*$|Total records:)/d') || exit 1

  count=0
  if [[ -n $rows ]]; then
    count=$(grep -c '^' <<< "$rows") || exit 1
  fi

  failed=0
  if (( count != 3 )); then
    printf 'FR-001: expected 3 records, found %s\n' "$count" >&2
    failed=1
  fi
  for id in SYN-001 SYN-002 SYN-003; do
    if ! grep -Eq "^\|[[:blank:]]*${id}[[:blank:]]*\|[[:blank:]]*[^[:space:]|][^|]*\|[[:blank:]]*$" <<< "$rows"; then
      printf 'FR-001: missing record %s with a nonblank name\n' "$id" >&2
      failed=1
    fi
  done
  if [[ $(grep '^Total records:' "$catalog") != "Total records: $count" ]]; then
    printf 'FR-002: expected the stated total to match %s table rows\n' "$count" >&2
    failed=1
  fi
  paragraph=$(sed -En '1 { /^# /d; }; /[^[:space:]]/,/^[[:space:]]*$/ {
    /^[[:space:]]*$/q
    s/^[[:blank:]]+|[[:blank:]]+$//g
    p
  }' "$catalog") || exit 1
  if [[ ${paragraph//$'\n'/ } != *'synthetic test data'* ]]; then
    printf 'FR-003: missing the synthetic-data notice in the first paragraph\n' >&2
    failed=1
  fi
  if (( failed )); then exit 1; fi
  printf 'Catalog checks passed (FR-001, FR-002, FR-003).\n'
)
```

Before T001 adds the catalog, the block fails because the file doesn't exist.
An extra row with an unexpected ID fails FR-001; if the stated total stays
at 3, it also fails FR-002.
