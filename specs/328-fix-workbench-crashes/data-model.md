# Data model: Working copy while a cycle starts

No stored field or file format changes. Only the order of steps changes when a
finished copy replaces an earlier one. `cycle stage` never takes the record
lock, so the last column doesn't apply to it.

| State | Earlier copy | New copy | Record lock |
| --- | --- | --- | --- |
| Prepared | In place | In the temporary folder | Held for the new cycle |
| Set aside | `previous-<id>` next to the target | In the temporary folder | Held for the new cycle |
| Published | Deleted, or named on stderr if that fails | In place | Held for the new cycle |
| Refused | In place, unchanged | Deleted | As before the command |
| Refused, name not restored | Complete in `previous-<id>`, named in the message | Deleted | As before the command |

If the command is killed while the earlier copy is set aside, that copy stays
complete in `previous-<id>`. No recovery command is added.
