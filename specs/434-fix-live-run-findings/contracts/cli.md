# Contract: Command line changes

| Command | Change | Compatible |
| --- | --- | --- |
| `meeting` | Accepts `--date yyyy-mm-dd` or `--date TBD` | Yes: optional |
| `meeting` | Accepts `--title TEXT` | Yes: optional |
| `cycle preflight` without `--draft` | The error also says that a private working copy is checked by the last review itself | Yes: same exit code |

`meeting` still prints its result in the same form. A wrong date, an empty
title or no open cycle exits with the existing error code and changes no file.

Compatibility: Calls without the new arguments behave as before. Records,
drafts and handoffs of earlier builds stay valid.
