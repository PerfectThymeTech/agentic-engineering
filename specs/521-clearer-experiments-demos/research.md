# Research

| Question | Decision | Rejected, and why |
| --- | --- | --- |
| Where is the setting changed? | In the working copy at the start of the cycle; the save writes it | A command that writes the project at once: Cowork usually can't write the project, so it would need a PowerShell block of its own before the cycle. It would also change the base that an upload is compared with |
| How does it survive an upload? | An entry in `cycle.json`; the import applies it | Uploading the manifest: the import skips it on purpose, because the PC owns it |
| Why not within an open cycle? | The issue asks for "from the next one", and the review and the approvals of a cycle rest on fixed permissions | Allowing it before the first review: one more state to explain |
| How does a request become an answer? | The existing `--from-request`, opened for `spike` and `demo` | A new kind of question or a field on the experiment: the gate would need a second rule |
| Could the assistant invent the request? | It could with a card, too. The plan and the storyboard still need their own card, before anything runs or is built | Storing the words of the request: more to fill in, and nobody checks it |
| "Prototype and video" | Reword choice 3, keep its code | A fourth choice: the cards have exactly three. Replacing "working demo": it's the only choice that shows real behavior |
| Complete commands | The rule "written with `workbench.py` means complete", checked by the helper's parser | Completing every short mention: about 70 places, and longer texts for nothing |
