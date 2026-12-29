# Contract: Command line changes

| Command | Change | Compatible |
| --- | --- | --- |
| `meeting` | Accepts `--date yyyy-mm-dd` or `--date TBD` | Yes: optional |
| `meeting` | Accepts `--title TEXT` | Yes: optional |
| `cycle preflight` without `--draft` | The error also says that a private working copy is checked by the last review itself | Yes: same exit code |

`meeting` without the new arguments still prints its result in the same form.
With `--date` or `--title` it also prints the saved `meeting`, creates no pack,
and `pack` is `null` as long as the cycle has none. A wrong date, an empty
title, no open cycle or a save that has already begun exits with an existing
error code and changes no file.

Compatibility: Calls without the new arguments behave as before, and existing
record, draft and handoff formats are unchanged. Pending build-stamped drafts
and reviewed handoffs still require the matching build that created them.
Finish pending work with that build before upgrading, or recover the complete
idle base as described in the [operating guide](../../../cowork/architecture-workbench/docs/operating-guide.md#upgrading-and-resuming).
