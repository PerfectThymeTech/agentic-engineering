# Research: agent-mediated saves

## Caller and evidence boundary

**Decision:** Cowork calls the existing connector. Workbench prepares a
validated inventory and checks independently delivered original bytes and
metadata, without needing direct connector access. Model text is not a
trusted transport. Keep unsupported cloud paths closed.

**Rationale:** A synthetic sample in an isolated task demonstrated
create-only upload, a first separate download and an identical local byte
comparison. The ordinary download did not deliver item/version metadata to
the verifier. A separate read-only service lookup exposed identity and
revision, but another download reused the earlier copy. The observations
agreed; they did not bind the downloaded bytes to that revision. No
conditional overwrite, independent reviewer or restart was demonstrated.
These are observations about one task, not platform-wide guarantees.

Microsoft documents [file tags](https://learn.microsoft.com/en-us/graph/api/resources/driveitem?view=graph-rest-1.0),
[content hashes](https://learn.microsoft.com/en-us/graph/api/resources/hashes?view=graph-rest-1.0),
[current downloads](https://learn.microsoft.com/en-us/graph/api/driveitem-get-content?view=graph-rest-1.0)
and [version-specific reads](https://learn.microsoft.com/en-us/graph/api/driveitemversion-get-contents?view=graph-rest-1.0).
A local SHA-256 comparison checks streams, not origin. A matching pair of
metadata reads or quickXorHash cannot substitute for proof of the version
returned with those bytes. A tool's ability to read a previous revision
does not establish a current-version guarantee.

**Rejected:** treating an uploaded file, service acknowledgment, matching
metadata pair, local copy or agent-assembled JSON as proof; changing tenant
policy; adding a backend; and requiring Python to invoke MCP. None satisfies
the selected trust boundary.

## Reuse the publication rules

**Decision:** Bound the first increment to the verifiable contract and the
unsupported live path. Use the same checks with simulated observations in
local tests. Distinguish an independently requested single-file comparison
from cycle eligibility. No CLI switch or user-supplied flag can assert a
trusted runtime.

**Rationale:** `workbench.py` already validates test records and cycle
history, binds review inputs and the displayed summary, orders publication
with `commit_groups` and detects prior publication by work identity.
The current filesystem lock is not a cloud lease. Approved connector
operations must guarantee conditional changes and replay-safe recovery;
the tested tool did not expose caller-supplied expected versions. See
[Work IQ tool reference](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq/mcp/tool-reference).

**Rejected:** changing `commit_cycle` globally (risk to existing modes),
trusting the last write callback (misses earlier lock and manifest changes),
or calling a mock a cloud driver. The existing packaged single-file helper
and `unittest` fixtures avoid adding installation or hosting requirements.
