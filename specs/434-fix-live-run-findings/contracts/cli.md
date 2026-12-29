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

Compatibility: Calls without the new arguments behave as before. Records,
drafts and handoffs of earlier builds stay valid.
