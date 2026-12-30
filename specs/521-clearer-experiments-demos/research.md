# Research

| Question | Decision | Rejected, and why |
| --- | --- | --- |
| Where is the setting changed? | In the working copy at the start of the cycle; the save writes it | A command that writes the project at once: Cowork usually can't write the project, so it would need a PowerShell block of its own before the cycle. It would also change the base that an upload is compared with |
| How does it survive an upload? | An entry in `cycle.json`; the import applies it | Uploading the manifest: the import skips it on purpose, because the PC owns it |
| Why not within an open cycle? | The issue asks for "from the next one", and the review and the approvals of a cycle rest on fixed permissions | Allowing it before the first review: one more state to explain |
| Does a clear request replace the card for "whether"? | Not here. The owner decides it, and it follows separately | Doing it with this change: `checkpoints.md` and section 9.4 of the design reserve it for the owner |
| "Prototype and video" | Reword choice 3, keep its code | A fourth choice: the cards have exactly three. Replacing "working demo": it's the only choice that shows real behavior |
| Complete commands | The rule "written with `workbench.py` means complete", checked by the helper's parser | Completing every short mention: about 70 places, and longer texts for nothing |
