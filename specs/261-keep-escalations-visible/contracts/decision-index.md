# Decision index rendering contract

Covers `View.render()` in `tooling/ci/triage_decisions.py` for a complete
view (FR-001, FR-002). Records and invariants are in the
[data model](../data-model.md).

## State text

| Entry | State text |
| --- | --- |
| Undecided, open thread | `undecided · Next: maintainer` (unchanged) |
| Marked: undecided, resolved thread | `undecided · resolved on GitHub, not a decision · Next: maintainer` |
| Claimed in the current render | `<action> requested · Next: triage` (unchanged) |
| Handoff | the blocked handoff text (unchanged) |
| Resolution pending | the recorded receipt text (unchanged) |
| Any other decision | `<decision> · Next: triage` (unchanged) |

The ID link, the order of entries, the Recommended and Evidence lines, the
escalation link, the handoff line, the header, the code and the reply
instructions render as before.

## Size boundary

The existing limit stays: at most 60,000 bytes of UTF-8 for the whole
rendered body, header and instructions included. `View.__init__` keeps its
check and its inline-only fallback.

1. Render with full excerpts. If it fits, that is the result, so every
   index under the limit reads exactly as in FR-001 and FR-002.
2. Otherwise, if any entry is marked and the index fits without markers
   (every entry unmarked, full excerpts), shorten only the Recommended and
   Evidence excerpts of marked entries to one common maximum of N
   characters. N is the largest value from 139 down to 0 at which the index
   fits. Cutting by characters never splits a multibyte character; the size
   is always measured in UTF-8 bytes. At N = 0 the lines keep their
   `Recommended:` and `Evidence:` labels with no excerpt. The escalation
   link still leads to the full text. Unmarked entries, IDs, links, order, state texts and reply
   options don't change.
3. Otherwise (over the limit without markers, or still over it at N = 0),
   render every entry without the marker and with full excerpts: the text
   from before this fix. The spec's size boundary edge case states this
   exception (Q5 A).
4. If that is still over the limit, the existing inline-only fallback
   applies, as it did before this fix.

Any index that fit before this fix therefore keeps every entry, ID, link and
reply option. Step 3 omits the marker. It's reached only when emptying every
marked entry's excerpts frees less than 38 bytes per marker, that is, when
those excerpts are a few characters long and the index was already that
close to the limit.

## Freshness

N is recomputed on every render from the current state and never stored.
The digest and the code don't change, and `choose()` and the 🔔 notice keep
comparing the stored index with a fresh render, as before.
