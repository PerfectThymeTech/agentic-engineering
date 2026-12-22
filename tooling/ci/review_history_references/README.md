# Reviewed review-history digests

This directory holds the reviewed aggregate digest files the hosted
review-history diagnostic compares against, one file per reference
version: `<reference>.json`.

The format and canonicalization are specified in
[`specs/254-review-history-diagnostic/contracts/reviewed-digests.md`](../../../specs/254-review-history-diagnostic/contracts/reviewed-digests.md).

Digest files arrive only through their own independently reviewed pull
request, computed offline from a reference version accepted under #241's
offline reference acceptance. A feature or diagnostic pull request never
adds one, and the hosted run reads them only from its trusted
default-branch checkout. The private identity reference never enters
GitHub.

The review, approval and operator procedure for any hosted run are in
[`docs/review-history-diagnostic.md`](../../../docs/review-history-diagnostic.md).
