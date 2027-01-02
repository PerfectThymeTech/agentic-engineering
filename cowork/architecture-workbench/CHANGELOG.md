# Changelog

All notable changes to the Cowork Architecture Design Workbench. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and each
skill follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
(design §5.1).

## [Unreleased]

### Workbench 2.0.0 candidate

- Look at each fact that a technology waits for once in every cycle. Before, a question
  that had gone to the meeting was never looked at again, even if a statement in the
  project answered it. `question next` now shows such statements with the command, and then
  offers the question in the chat, whoever can know it. An answer that somebody has
  promised for a later date or cycle isn't asked for before that. "You decide" has to be followed by
  an inferred answer or a handover. `arch-options` can't finish before that, or if it only
  names a direction although no fact is missing (#709).
- Name each missing fact once in the brief, with the technologies that wait for it (#709).
- Save only what `cycle handoff` has exported. `upload prepare` refuses every other draft
  before the upload, `cycle import` and the block before they write anything. All say what
  to do. `cycle stage`, `cycle preflight --before-review` and `cycle start --draft-only` are
  gone: they only served drafts written by hand (#642).
- Remove the rehearsal of saves through a connector, which only tests used. `mediated check`
  and `mediated compare` stay, and such a save is still not enabled (#660).
- Shorten the texts that Cowork reads: each rule stands in one place, and history is
  gone (#659). Remove the last descriptions of a way without the helper (#658).
- Give a promise to the customer its condition, or take it out, if an open risk,
  question or contradiction stands against it (#703).
- Decide with facts from an old source. Before, no technology was decided if the page
  about the systems was older than 90 days. Now a statement counts until a newer one
  replaces it, and the helper asks once for each old source whether it's still right. A
  yes makes its statements current; the acceptance waits for it (#701).
- Let a later statement of the person who decides replace the earlier one, instead of
  recording a contradiction. The reading before a save shows who said what and when
  (#702).
- Show pictures on slides without the marks of the team: no legend, "?", IDs, "Human
  approval:" or notes about sign-in. The helper draws them from the same source, blue
  for what is built and grey for what is around it. The picture in the project keeps
  the marks (#700).
- Write the brief once. The helper fills sections 2, 5, 6, 10 and 12 from the
  registers, as it does with 11: one line per entry, and a link where another page
  has the rest. The answers and the results of product research are in the context
  summary, all risks are in the backlog. A project from an earlier build loses its
  hand-written copies at the first `render handoff`: table rows and list items that
  name a registered entry. All other text stays (#685).
- Accept the answer to the OneDrive question of a test project under the person's own
  name. Say first that the set-up must be saved on the PC, name what an early yes waits
  for before the upload and the save, and list the empty sections of the brief once.
- Stop a danger that grows already before the meeting: a new risk names the action,
  the person who can stop it and a date, and the helper puts it first on the agenda,
  the cards and the summary page. The Workbench only proposes it (#674).
- Calculate dates before they are used: the earliest date after a notice period or a
  check, which no option can count on earlier (#675), and the work against the
  available days (#669).
- Keep a yes that comes before a decision can be accepted. The pages say who agreed
  and when, `adr accept` says what is missing, and nobody is asked again. An answer
  for several decisions is recorded for each of them (#688).
- Name things by their title on the status page instead of "the reference" (#689).
- Show a building block as confirmed once all its decisions are accepted: in the
  register, in the brief and in the pictures, which are drawn again (#692).
- Put time, place and limits of the meeting at the top of its pages
  (`meeting --details`), and name on a decision page every statement that the accepted
  record cites and a newer one replaced (#693).
- Draw context and container views with larger text, and start the browser again if
  it hangs.
- Read every text that still counts against what the cycle brought before each save.
  `review checks` lists both, the reviewer records a result for every entry, and the
  review can't be written while one has no result or isn't corrected. This replaces
  the checks CS-06 and DQ-09 and the `compare` list (#684). A finding of an earlier
  cycle that is done is closed there, also if it was corrected after that cycle's last
  review. A question about something that a binding rule forbids is closed, too (#687).
- Make the agenda and the requested pages before the review, so that it reads them
  (#656). Take an answered item off the agenda (#676), and name who accepted what a
  proposal replaces, when, and the reason (#681).
- Check every decision after a new or changed must: it holds, it holds with new
  facts and a new reason, or it's decided again. An outdated must becomes `obsolete`
  (#679).
- Make slides that a customer can see as they are: a title page, titles that say the
  message, a date, figure or topic in its own column, each picture on a whole slide, page
  numbers, and at most ten slides. A picture that is hard to read stays out, and a
  warning names it (#691).
- Compare each scene of a demo with the project's rules before its storyboard is
  shown. The card says what was left out and why, and the page has one notice about
  simulated data, not two (#686).
- Show the open checks of a decision after its acceptance, too: "Still to check" on
  its page, and "in force, 3 checks open" in the brief (#677).
- Draw sequences that can be read on a slide. Long texts are broken at the width
  that leaves the largest text, and an arrow carries only its short text. Protocol
  and sign-in are in section 6 of the brief (#678).
- Draw solution and security views that can be followed: straight arrows, and a view
  for each flow as soon as there are more than two. `diagrams draw` names arrows that
  run through a box or along each other, and texts that are too small (#682).
- Ask what is open: every cycle starts with a round, also if nothing blocks a
  decision. Before, a cycle could end without a question although important ones
  were open (#672).
- Show every statement of a contradiction on the sheet and the card. With more than
  two, `sides` says which stand together (#666). A statement that was taken back is
  no longer offered, `lint` names the contradiction, and an answer settles it (#673).
- Start the first cycle of a new project only after the PC saved the set-up. Before,
  the first save could be refused at the end (#665).
- Treat "You decide, and tell me why" as a task: the answer is inferred from the
  sources, or the question goes to somebody who can know and becomes an open check.
  It's never shown as a proposal, and the decision can be accepted. A question that
  is passed on exists only once (#667).
- Let an answer follow its statement: if a newer one replaces it, the pages show the
  newer one with its source and what was said before. Nobody is asked about a
  contradiction whose side was taken back (#680).
- Record a statement again if the earlier one is outdated. Before, a fact that was
  confirmed in the same words was thrown away (#652).
- Save after a corrected fact without another approval, also if the accepted record
  lists the old fact as its source (#653).
- Accept the third proposal in a row, and close with `render handoff` the proposals
  that an older build left beside the accepted record. `lint` names them (#654).
- Keep correct sentences in a decision record: a condition such as "if the decision
  is not accepted", the past and another record no longer stop the acceptance (#655).
- Recognize a correction if the corrected fact was in the list already, keep two
  open checks that differ only in brackets, and don't show "none" as a check (#657).
- Skip the test that draws pictures where the browser can't draw at all, except in
  `Project checks` (#663).
- Draw readable solution and security views: arrows carry only step numbers, and all
  steps between two boxes share one arrow. The texts, protocols and sign-ins are in
  the sequences and in the brief's table of flows. `diagrams check` no longer asks for
  them on the arrows, and it names a view that still has them (#644).
- Keep files that Cowork makes for the meeting in the meeting's folder, with one
  PowerPoint file per meeting (#645), and call an open action "not done yet" (#647).
- Name in `lint` what an older build left open: a second choice of the same option
  beside a corrected fact, and two open proposals for one decision, each with the
  command that clears it (#646).
- Remove the way without the helper from all skills. Cowork took it when `cycle
  start` asked for something, and so skipped every question, approval and review.
  If the helper doesn't run or refuses, Cowork asks the person or stops. `cycle
  start` says what to ask about OneDrive, also for a downloaded copy. `cycle
  handoff` takes the same downloaded copy, and `upload prepare` refuses a draft of
  another build before anything is uploaded (#642).
- Keep an accepted decision accepted when a fact behind it is corrected and the
  technology stays. `option select` with the same option needs no new record and no
  new acceptance. The pages show the current fact and reason, and one dated line
  says what was corrected. `lint` names a decision with a corrected fact (#635).
- Return the closest statements of the record with `question add`, so that Cowork
  doesn't ask what it already knows (#636).
- Write every page that a person asks for as a draft in the meeting's folder (#637),
  and compare deadlines with the time that people have (#638).
- Record the same statement from the same source and person only once. A repeated
  `add` returns the existing ID (#639).
- Look up every invented name of a demo on the web, and replace it if it exists
  (#630).
- Leave out of a demo what is still undecided, or say in that picture that it's
  open (#631).
- Name the browser that checks a prototype in Cowork, also at phone width. The card
  for the final media names only what was checked (#632).
- Don't record a wish or an opinion against a rule in force as a contradiction. The
  rule applies until somebody who may change it does so (#634).
- Record an acceptance only for what the page says: if it names something else,
  change the page first or ask. A yes to a provisional decision is kept as evidence
  and in the reason (#633).
- Check every accepted decision after a new or changed must, and say on the agenda
  in one line each whether it still holds and why. Checks that are still open after
  an acceptance become questions, so that they stay on the lists (#624).
- Use free places in a round for what decides how a must works (#625).
- Put the numbers that a decision rests on onto its page, with calculation and
  source (#626).
- Close a proposal that nobody accepted as soon as its successor is added. An
  accepted record stays in force until CP5. The table names what rules an option
  out next to its points. Once a replacement is proposed or accepted, it says that
  its points belong to the earlier decision, and names no leader (#627).
- Say everything about a decision in one place. Scores, recommendation and
  decision stand only in the generated part of an option page; open questions and
  checks only in that of a proposed decision record, which keeps them when it's
  accepted. `adr accept` names every open check, wherever it stands in the record,
  and refuses a text that says the decision isn't accepted yet. `review checks`
  lists the written lines and diagram sources that name what the cycle settled
  (#611).
- Show a settled contradiction as the statement of the chosen source with name
  and date, not as "Source A is correct". Two statements that can both be true
  are no contradiction (#614).
- Keep the actions and open items of the last agenda until a source or an answer
  says that they're done or no longer needed. The review checks it (#618).
- Start the Workbench also for an experiment, a demo, or new files and answers for
  a saved project. If it isn't clear which project is meant, ask once (#619).
- Ask one thing per question, and only what is missing after a partial answer.
  After "I don't know yet", the question goes to the person who can know it (#620).
- Offer the person who accepted a decision according to a source first, with that
  source, and the user's own name only if nobody else accepted it (#621).
- Check before the upload whether the save will be accepted. `cycle handoff` and
  the last `cycle preflight` of a draft refuse an open finding with the same
  sentence as the save, and say what to do (#613).
- Ask about money, success and a failure of the solution right after the facts
  that decide a technology, if no source answers exactly that. An ID passed with
  `--known` has to answer exactly the question (#615).
- Follow a decision's own earlier condition when it comes true, or say under
  *Why* what outweighs it. The review checks it (#612).
- Check every must before technologies are scored. It's no weighted criterion,
  and a technology that isn't shown to meet it isn't recommended while another
  one meets it (#591).
- Don't treat a rule from a policy, contract, manual or standard in force as
  doubtful solely because of age. See the
  [confidence rubric](skills/arch-context/confidence-rubric.md#rules) for when
  the exception applies (#592).
- Add `arch-research` to both layouts and route uncertain feasibility to
  cited public documentation before considering a spike. Product evidence
  does not establish customer requirements or deployment readiness.
- Reopen an exact shared folder in a new session. Distinguish read-only
  access, writable synced mappings and personal test records.
- Ask the technical user as the lead, five questions per round by default
  and ten maximum. Resume the same card or explicit Stop/Continue choice.
  Separate Microsoft guidance from customer-owned requirements.
- Allow a reviewed, provisional discovery brief without a fictional
  diagram. Transfer one private reviewed folder and verify the named local
  commit item by item, manifest last. No verified cloud write is implied.
- Checkpoint each attempted write and its verified result. Keep the prior
  cycle current and block other writers through `verification-pending`.
  Recover the original save without replay, or verify a complete owner
  restoration. A restored base is not a new commit.
- Require current `--mapping-evidence` for shared helper operations. Bind
  R5/R6 to the original group URL and record before reopening through an
  organizational shortcut. Personal storage remains test-only.
- Keep every technical answer in the brief, grouped by topic, with its
  question, respondent, date, source, status and ID. Content answers now
  need `--response-source` (`human`, `delegated` or `scripted`). A delegated
  response is a labelled proposal: its question stays open until a named
  person confirms it. Older answers are not rewritten.
- Show the title and address of every public source before a person includes
  it or reads a finding from it. Unsafe or untitled sources are withheld.
- Check a test record against its own location and ID. A mismatch or a real
  record in personal storage is named with a next step.
- Before a cycle in a synced folder, ask one Yes/No question: is OneDrive up
  to date, and is nobody else editing? The answer lasts at most an hour and
  only until a save completes. It never overrides an owner, a pending
  verification or recovery.
- Carry work out of a chat that can only read the record: `transfer pack`,
  `show` and `apply` add the whole set after one named confirmation, or
  nothing. It grants no decision, review or save approval. A record file
  changed since the cycle started stops the set, and new questions carry
  the transfer ID so an interrupted set is found.
- A synced test record asks the same Yes/No question before
  `readiness --write`.
- Say what each kind of access allows: a writable task folder, a link, a
  read-only copy or Cowork's own file tools. Uploaded files are never a save.
- Save from Cowork by uploading the files directly, normally with one prompt,
  also for a new project. The last card names the target folder. Cowork looks
  that folder up first and uploads to exactly this one. A new project
  records the web address from this lookup. The upload
  holds a list of its files, and the PC names what is missing or changed.
  Until the step on the PC is done, the upload is only a transfer.
- Keep the upload of a long cycle small: the results of all steps and review
  rounds travel in one file, and the PC unpacks and checks each one. More than
  50 files go in several steps, and the card names the number of approvals. It
  also says what to do when an upload stays silent.
- Finish an upload with one PowerShell block. It calls the new `save` command,
  which checks the files, asks about sync and access, shows a short summary and
  asks for the final Yes in the terminal, without a card in Cowork. It prints
  one line with a check value to copy back. The same block picks up an
  interrupted run. It waits several seconds for a file that OneDrive holds, and
  otherwise says to run the same block again. It says that it can't finish a
  save only when an announced write is really open.
- Keep the pages in line with the answers. An answered check leaves the
  decision page, the brief and the agenda, a check in a decision record appears
  there too, and the review gets a list of checks and sentences that a later
  answer or decision may have overtaken.
- Leave the mode, the maturity and check numbers off the start and status page.
  The question sheet names the two people of a contradiction, and a check before
  the acceptance says who can settle it.
- Say more plainly where a decision stands: the status page no longer says
  "Nothing waits for a decision" before the decisions are accepted and lists the
  technologies without one. A deciding fact quotes the statement instead of
  "Source A is correct". The agenda and the slides leave out the counts and
  the state of the review.
- Save each new or changed diagram as a PNG picture, too. `diagrams draw`
  uses the browser in Cowork or on the PC, without internet access, and
  replaces `render-diagrams.sh`. Without a browser, a cycle goes on and says so.
- Give a busy PC 60 seconds to draw a picture (#604). The message says whether
  the browser or the drawing scripts are missing. The guide recommends the 13
  individual packages, because the single one has no drawing scripts (#602).
- Ask only one card before a new project is uploaded. Its question has the full
  target folder (#603).
- Say "not saved yet" instead of "pending: not committed" on the cycle summary
  and in every status. The check of the pages knows both wordings (#605).
- Make a PowerPoint file from the slide outline, with the current pictures.
  `render handoff` writes `slides.pptx` next to the outline.
  The context and container templates now run from left to right, so that
  their text stays readable on a slide.
- Shorten the generated pages. The brief, the agenda, the slide outline, the
  cycle summary and the status page give a contradiction and a decision one
  line each, with the link. Both statements of a contradiction stand in the
  context summary, and as the options of its question in the question sheet; the
  reasons for a decision stand on its own page. Research
  without a source title no longer shows "None", and the brief can't say that
  there is no context view once there is one.
- Fix `route --root` and `question add`, which stopped with a traceback, and
  pass `--mapping-evidence` on to both.
- When a folder can't rename directories, as in some Cowork session folders,
  `cycle start`, `import`, `stage` and `handoff` stop with nothing changed
  and name a checked folder to use instead. An earlier working copy is
  deleted only after the new one is in place.
- Save a cycle whose answers end the sparse context. `assess --handoff`
  can be repeated until the cycle creates its first decision point, and the
  last review, `cycle preflight`, `handoff` and `commit` name it when the
  evidence no longer fits. The first decision point needs a fitting handoff.
- When a temporary folder can't be deleted, a finished `cycle handoff` and
  the other commands that use one keep their result and name the folder to
  delete. They no longer fail or hide the real error. `cycle discard` still
  fails if the working copy stays.
- Show everything a person needs to choose in the question itself: why it
  matters, what is known, public sources and, after Explain, the
  explanation. `question answer --choice 5` now needs `--text
  "<explanation>"`. Stop or Continue names the open points and the save
  status. Skills post the full target path before Cowork asks for a folder
  or an upload.
- Show open major findings under *Checkpoints waiting for a decision*, and
  accept a corrected agenda as proof in the next review.
- Keep committed pages correct: `render handoff` refuses a save status in
  the brief, agenda, question sheet or slides, and a CP8 request on any
  page. The commit adds who confirmed CP8 to the summary.
- Refuse an option for a decision point that can't be created yet, so it
  can't stay behind and block saving. In a draft, the message names the
  fields in `cycle.json` instead of `assess --handoff`.
- Let a cycle continue after a failed step, lost empty folders or a wrong
  creation time. The latest result of each skill counts, and a failed review
  can be retried in every round and in a transferred draft. Lint no longer
  requires the four folders that `init` leaves empty. The Workbench sets the
  creation time and cycle of new items itself.
- When the working folder can't be read, `cycle discard`, `cycle start`,
  `cycle import`, `cycle stage`, `cycle preflight` and `cycle status` stop
  and say that the working copy may still be there. With Python 3.14 they
  took it for a missing folder. The same applies to the cycle files in it, so
  an unfinished working copy isn't deleted or replaced.
- Ask what the solution needs, and decide the technology. No question offers a
  technology or asks whether to use AI: 25 questions of the bank are reworded
  and 3 are new. One shared list names the candidates and the facts that rule
  them out. The Workbench decides with `option select --reason`, shows why, and
  marks a decision as provisional while a fact is missing. Objections are kept
  with their outcome. CP3 stays for rules and risks; CP5 and CP8 stay with a
  named person. Don't go back to an older package once a project has such a
  decision.
- Hand an unanswered question over to the person who can know the answer, or
  replace an old question about a technology, with `question follow-up`.
- Make a technology decision final as soon as its own facts are there. A fact
  counts wherever a person gave it: in the conversation, on a card or in a file
  (`question answer --evidence`). Other open topics no longer hold it back, also
  in a first conversation. The last answer names the decision to repeat, and the
  review reports one that is still provisional without need (`DQ-08`).
- Take the text and the conditions of a decision from one source. `--reason` now
  takes only why, what would change it and what to check before the acceptance;
  the helper adds the deciding facts (`--fact`) and what is missing. The
  conversation, `option text`, the brief and the decision page show the same
  text. The helper writes sections 4 and 9 of the brief.
- Name only the test agent in a test project. The helper writes "Test agent" for
  everybody who starts, answers, approves or confirms, whatever name it gets.
  Owners, deciders and people in the notes keep their names. Every page says
  that it is a test, and a real project refuses that name before a save.
- Approve the official Microsoft documentation once per project
  (`approve --checkpoint CP1 --official-docs`).
- Name a checkpoint on the status page only while it waits.
- Correct the steps for spikes and demos, which ended at a closed gate. The
  question gets no `ref`, the plan and the storyboard no longer ask for an entry
  after their approval, and spikes and demos are switched on before a cycle.
- Make better prototypes and videos. Cowork builds both itself, unless the
  project names a tool. It clicks every path of the prototype, also at phone
  width, and the person tries it before a video is made. A few rules for the
  look replace the title cards: one notice, people using the solution, at most
  two text slides. The complete disclosures stay as text next to the media.
  The prototype is saved with the video, and a small experiment script with its
  evidence. An experiment can name `cowork` as its environment.
- Make experiments and demos clearer. The plan and the storyboard stand above
  their card, the meaning of a result follows at once, and "clickable prototype
  and video" is one choice. A clear request is the answer to "whether": Cowork
  stores the person's words, switches it on, and the first card is the approval of
  the plan or storyboard. `cycle start --enable spike` or `demo`
  switches them on for the project; the save stores it, also after an upload.
  Every command that a skill writes out can be run as it stands.
- Make the first demo video playable and spoken: H.264 and AAC, checked before its
  card, and "no voice" only after a failed try. Each version has its own file name,
  which the card of the final approval names. After a change to the prototype, the
  person can try it again before the video. The card of an experiment's plan says
  what counts as a failure, and the next card starts with what the result means.
  The helper also puts it first on the card before an upload and on the one for
  Stop or Continue, as long as the experiment ended in this cycle.
- Treat a new version of a saved demo as a demo of its own, with its own storyboard,
  approvals and files. The start page shows the next version number, starting at
  "Version 2: …"; the old versions stay.
- Say only once in a demo that it's simulated: one notice that stays visible and, in
  a video, one sentence at the start. The end says what gets better for people. The
  complete disclosures stay as text.
- Correct six points from a live run. `meeting --date` and `--title` set the
  next meeting in an open cycle, also in an existing pack, and an import takes
  them over. The agenda leaves the state of findings to its generated part, so
  a finding closed in the last review no longer looks open. A card returned
  without a choice is Skip. Stop or Continue names the questions without any
  answer first, the brief lists the open risks, and the check before the last
  review is only for a draft folder.
- `package-skills.py --check-only` also checks the generated files of both
  layouts. The single-skill entry had 17 characters left without notice.
- Routing, question and mapping evidence contracts changed. Finish pending
  cycles on their original build before moving to this 13-role candidate.
- Ask about each upload of a cycle on one card that shows contradictions
  between sources first, then open questions with who can answer them, the
  decisions, the requirements, the next meeting and the target folder
  (`question summary --upload-to`). The card for Stop or Continue names
  contradictions first, too.
- Write the cycle summary, the question sheet and the context summary
  completely from the registers (`render handoff`, `render context-summary`).
  Own text that names a finding is reported with its line. An earlier context
  summary is replaced once. The backlog shows the next meeting, and each save
  records the new sources and the current readiness.
- List what is open on the status page in one table: what it is, who can settle
  it, what it means, reference. All findings and readiness notes use plain
  words. A mandatory requirement without a part of the solution is a finding
  only once a part is designed; before that, one line says how many wait.
- Report a product in the brief, an option or the reason of a decision that the
  cited evidence doesn't mention (EV-06). The reviewer compares the rest of each
  cited statement (EV-07).
- Settle a finding of an earlier cycle that the checks no longer report. As
  before, finish a cycle with the package it was started with.
- Keep the check of a long source location fast.
- Tell Cowork right before each upload how to upload with one prompt: the result
  of `upload prepare` and `cycle handoff` names the rule and the number of files.
- Continue the same cycle after a new note. A source that a person approves after
  the last review allows up to three more reviews; answers and approvals stay.
  `add SRC` says what is repeated and which upload to delete first. On the PC, an
  unchanged copy of an earlier upload is replaced.
- Let `cycle discard` say what it removed, release the person's own lock, and say
  so if there was nothing to discard.
- Ask for what a decision waits for. The question comes first in the round,
  whoever can know the answer, and a round that ended by itself goes on for it.
  The check before the last review and before a save names one that nobody was
  asked. Only a fact that can lead to another technology keeps a decision
  provisional; `option select` refuses other conditions, and an open linked
  question becomes a check before the acceptance.
- Write the text of a decision with one line per fact, the answer instead of the
  question, and for each missing fact who can know it and which technology wins
  otherwise. The status page names each decision with its technology and state.
  A direction marked "Provisional, no decision yet" goes away with the first
  decision.
- Take a plain yes when a review no longer raises a blocking finding. Its card
  offers yes, no and later; the exact phrase is no longer needed.
- Name who can settle a contradiction also after a partial answer.
- Go on when an update left files behind that the package no longer has, as
  Cowork does. `build-info` names them (`additionalFiles`). A missing or changed
  file still stops the skill, and the message names it.
- Ask for every fact that decides a technology before a round ends (#512).
  `question start` needs `--decision`: the technologies that the round is about,
  or `none`. `--known CODE=ID` names the facts that the record already has. The
  helper asks for the others first, refuses to end the round or to save while
  nobody was asked, unless the person stops, and names what stays open, with the
  role that can know it, in the brief, the summary and the cards. New fields:
  `decides` on a question, `technology` on a decision point. Saved projects stay
  valid.
- Compare the names on the pages with the record before each review and before a
  save. A page that names another person whom the project knows as asking,
  choosing or approving stops the step, in real projects too; the message names
  the file and the line. A name that the project doesn't know is a warning, so a
  product or a pattern no longer stops a save (#601).
- Enter "Test agent" in a test project also for owners, deciders and statements
  that somebody typed. Every page has the test note exactly once.
- Keep the names of the people in stored notes in a test project, also for notes
  that came with the new project. Statements that lost their name stay as they are.
- Give the meeting folder its new name when the date or title changes.
- Name a provisional decision or a direction with its technology and what it waits
  for on every page: brief, agenda, slides, cycle summary and status page. No page
  says any more that nothing is decided while a direction is recorded.
- Name each experiment and each demo with its state and links on the start page, the
  status page, in the cycle summary and on the card before a save. The brief shows
  the finished ones under "What we tried and what we showed".
- Fill the risk table of the brief from `risks.json`. A demo or an accepted risk that
  follows the last review doesn't ask for another review of the brief.
- Ask in at most two sentences before an upload and at the end of a round (#514,
  #547): what the cycle brings, what is open and how many questions wait, in
  numbers. `message` stands directly above the card with the names, the full folder
  and the hints. The complete list of open points is in `details`, comes after "Not
  now", and stands in the terminal before the save.
- Ask for facts that change something (#573). What a source or an answer gives or makes
  pointless is passed with `--known`, now also during a round (`question next`), and
  withdraws a question that nobody saw. Licences, who runs the solution and how long data
  about people is kept are asked before a decision is accepted.
- Don't take products and patterns for people when a save checks the names on the
  pages (#557): "Private Endpoints selected for all data stores" passes.
- Say it plainly (#539): no IDs in the list of open points and in the open facts of a
  conversation, no default on an approval, the site instead of the address of a
  public source on a card, and no internal notes in the terminal. Notes that a person
  named for a new project aren't asked about again in its first cycle.
- Answer text that somebody types into one of these cards in a visible message.
- Name the sentence for a new conversation after every save (`continueWith`), and
  leave out the terminal's warnings about a missing image.
- Save a project with Office files or PDFs that Microsoft 365 changed after the upload,
  for example with a sensitivity label (#587). The check on the PC only looks whether
  they're there, aren't empty and have the right format, and names them. All other files
  are still compared exactly. A file from OneDrive or SharePoint that's attached in the
  chat is registered with its address and no longer copied.

### Workbench 1.3.1 candidate

- Require explicit Skip instead of defaulting a missing reply. Preserve
  the same pending question when a picker returns no action. Capture
  baseline findings before follow-up repairs and allow the active
  question sheet to prove an authored correction across reviews.
  Flag sequence-note syntax that breaks rendering and require visual
  inspection separately from diagram source checks.
- Check the actual draft against its original base and build before
  transfer. Distinguish pending import, private unverified staging and
  publication. Preserve immutable review reports and receipts, recheck
  changed corrections, and enforce the three-round limit.
- Enforce selection and acceptance dependencies, separate advice from
  effective choices and bind blocking dispositions to their actual
  prompted answer and review. A scripted route grants no approval.
- Serialize local writers around manifest replacement. Rehearse private
  staging before copying a synthetic record to a synced test location.
  This does not guarantee cross-device exclusion.
- Present five named answers plus native free text. Persist Skip, repeat
  Explain without consuming another slot, preserve conflicts and resume
  the saved card. Reconcile handoff pages, scores and maturity-specific
  view sources while protecting authored notes and accepted decisions.
- Align all twelve role versions and both layouts. Exercise pending PC
  transfer separately from committed goldens. Live Cowork behavior and
  rendered-image quality require separate observation.

### Workbench 1.3.0 candidate

- Bind CP3 to the visible option and reviewed criteria. Render all conditional
  branches from one model. Link partial replies to the actual outstanding
  question and preserve attributed answer events through later corrections.
- Separate the live queue, pending gates and meeting backlog. Keep skipped
  gate history, escape Markdown cells, and show consequences on native cards.
- Protect all register and trace history, prevent reinitialization and
  reserve distinct cycle-specific meeting packs without overwriting notes.
  Stage generated commit files separately; resume the saved phase and card.
- Bind the review handoff to actual report and design inputs, surface
  carried consequences, and verify current renders and approved demo bytes.
- Prefer explicit output-only instructions, display unverified Workspace
  associations and readiness exceptions, and expose the same content-based
  build ID and complete skill version map in both layouts.

### Post-1.2.0 fixes included in the candidate

- Bind drafts to an immutable record instance and base, and enforce readiness,
  provenance, human checkpoints, decision links, re-review evidence and final
  meeting coverage before commit. See the [upgrade and recovery instructions](../../docs/architecture-workbench.md#which-manual-step-applies).
- Preserve the effective mode, live question budget, render history and the
  confirmed delta across retries. Refuse fixture reuse. The combined skills
  archive is transport only; use an empty package output directory.

## [1.2.0] - 2026-12-14

Implements design v3.1: the fixes from the first Cowork run (C001) and the
owner's direction to run execution-first with native, one-at-a-time
questions. All twelve skills and the question bank are at 1.2.0.

### Added

- `skills/_shared/interaction-standard.md`, packaged and installed into every
  skill: one native single-select question at a time (`ask_user`; the full
  question as the visible title; five options in the six-choice order plus
  free text; Skip is no answer; an explicit text fallback that keeps all six
  choices; no assumed choice limit), and a presentation standard (status
  line, facts with sources, restrained icons, tables, numbered steps,
  captioned diagrams, ledgers kept in the artifacts). `package-skills.py`
  checks that every SKILL.md points to it.
- `question card --format native` (the `ask_user` request), `question
  budget`, `question stop --reason`, `question next` `ask` and `forMeeting`,
  `card --mark-asked --person-requested`, `question answer --from-request`.
- `diagrams sync` (rendered files or `renderStatus: source-only`).
- Approval `basis` and `quote` (`approve --basis explicit-request|prior-decision`,
  CP1 only).
- Deterministic checks EV-06 (a statement names what its source doesn't) and
  PR-02; lint of false "question limit reached" claims, of stop reasons the
  counts contradict, and of the open cycle's stored envelopes.
- Schema fields: question `askedBecause`; cycle `clarification` and the new
  question counts; approval `basis`/`quote`; evidence `quote`; envelope
  `warnings`; review `resolutionRefs`.
- `arch-orchestrator/commit-modes.md`; contract script
  `execution-first.test.md`; golden checks `live-questions-justified` and
  `no-false-cap-claims`; regression tests for every C001 finding.

### Changed

- Execution first: the skills use known context before asking, ask only what
  blocks the next step, one at a time, never in batches or with "continue?"
  prompts, and complete all safe work in draft mode.
- Golden projects carry their sources in `01-Evidence/sources/`
  (review-regression gets its own `inputs/`); lint flags a registered path
  that doesn't exist.
- `cycle import --draft` accepts a Cowork task's `output` folder;
  `cycle status`, `cycle import`, and `cycle summary` say "pending: not
  committed" explicitly.
- A judgement finding is settled by re-review only with what resolved it
  (`--no-longer-detected F-###=Q-###`).
- A missing diagram renderer is a warning, not an error or a finding.
- The verification backlog lists every open customer question (not asked
  yet, to verify, deferred); the text card is short and plain.
- Every card format shows what's known even without `whatWeKnow`: a conflict
  question's two statements (source A, then source B, with speaker and date)
  on choices 2 and 3, otherwise the current evidence.

### Removed

- The golden check `min-questions` (an arbitrary minimum).

## [1.1.0] - 2026-12-13

Implements design v3, which resolves the 33 gaps and 3 platform facts found
in v2 ([`docs/design-gaps.md`](docs/design-gaps.md)). All twelve skills and
the question bank are at 1.1.0.

### Added

- **Draft mode (D2).** When Cowork can't write the record or run the helper,
  it drafts the cycle in `{project}/Architecture-drafts/<cycle>/` with its
  base cycle and stops at CP8. `workbench.py cycle import` turns the draft
  into a working copy on the PC (refusing a record that moved on or a held
  lock), then `cycle summary` and `cycle commit` finish it. Direct mode,
  when both work, needs no manual step.
- **Settlement by re-review (D1).** `review outcome --write
  --no-longer-detected F-###` lets the reviewer report findings it no longer
  sees; `finding settle` resolves the non-blocking ones as "resolved by
  re-review" and returns blocking ones for a person (CP6). `cycle summary`
  lists them (`autoResolved`), and `delta.md` marks them.
- `question defer` (`unknown-verify` → `deferred` with an owner and a date).
- `init --test-record` and `project.testRecord`: R5 is an exception for a
  test record in a local folder or personal OneDrive, and START-HERE and
  current-status carry a test banner. A `local` backend is always a test
  record.
- The reserved topic `TOP-process` for checkpoint questions (CP1 source
  inclusion, CP6 finding disposition, the demo question): L0, for the
  project owner, never on the customer question sheet, in the verification
  backlog, or in the sparse-mode cap; pending ones are listed in
  `current-status.md`.
- Lint: a blocking finding can't be resolved by re-review, and every other
  disposition needs a named person.
- Golden check `settled-by-re-review` for `review-regression`.

### Changed

- Depth gating follows §12.2: an L3 question must block a decision point,
  and an L4 question needs maturity M3. `question next` reports the reason,
  `question card` refuses, `question add` warns, and QQ-03 flags one that was
  asked.
- Choice 5 (explain) re-presents the card with the question `asked` again;
  `explainCount` and the history keep each explanation.
- `04-Diagrams/icons/VERSION.txt` is refreshed from the manifest's
  `capabilities.iconPackageVersion` (the single source of truth) at commit.
- `is_named_person` rejects the re-review resolver name.
- The skills' A4 and A8 fallbacks point to draft mode instead of a manual
  upload; discarding a cycle in Cowork lists the files to delete by hand;
  Copilot Code spike results are copied back into the spike folder.
- `docs/implementation-design.md` is design v3 with a change log; v2 is kept
  as `docs/implementation-design-v2.md`.

## [1.0.0] - 2026-12-12

### Added

- Twelve skills at 1.0.0: `arch-orchestrator`, `arch-onboarding`,
  `arch-context`, `arch-discovery`, `arch-clarify` (with an eleven-file
  question bank covering all fourteen topics at L0–L4), `arch-options`,
  `arch-visualize`, `arch-adr`, `arch-spike`, `arch-review`, `arch-demo`, and
  `arch-meeting`.
- Fourteen JSON schemas from design §8, plus `common.schema.json`.
- `tools/workbench.py`: the deterministic rules (project tree, IDs, schema
  validation, artifact lint, the six-choice contract, mode and maturity,
  question priority and depth gating, routing, review outcome, spike and
  demo gates, lock, and the ordered cycle commit).
- `validate-schemas.py`, `lint-artifacts.py`, `render-diagrams.sh`,
  `install-skills.py`, and `package-skills.py` (Cowork upload zips and the
  single-skill fallback).
- Four golden projects with fixtures, unit and contract tests (CT-01 to
  CT-14), conversational contract scripts, and the evaluation rubric.
- Documentation: platform verification (A1–A10), operating guide, vision
  mapping, and design gaps.
