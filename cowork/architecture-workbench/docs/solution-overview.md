# Cowork Architecture Workbench: solution overview

This document explains what the Cowork Architecture Workbench is for, what it
does today and where it is going. Use it as the source for a short pitch or
for a longer presentation. The [slide map](#slide-map) at the end shows which
parts and pictures fit on which slide.

As of 2026-12-31, version 2.0.0 candidate. It's a working candidate, not a
released product.

**Contents**

- [The pitch](#the-pitch)
- [How to read this document](#how-to-read-this-document)
- [1. Which gaps are we seeing?](#1-which-gaps-are-we-seeing)
- [2. What are we trying to address?](#2-what-are-we-trying-to-address)
- [3. How are we trying to address the gaps?](#3-how-are-we-trying-to-address-the-gaps)
- [4. What does it do today, and how?](#4-what-does-it-do-today-and-how)
- [5. What are the technical details?](#5-what-are-the-technical-details)
- [6. What is the future outlook?](#6-what-is-the-future-outlook)
- [Slide map](#slide-map)
- [Sources](#sources)

## The pitch

**In one sentence.** The Cowork Architecture Workbench turns meeting notes into
an architecture that people can check: it asks for the missing facts, decides
the technology with reasons, and keeps every decision in one shared record.

**In 30 seconds.** Architecture work starts with incomplete notes. Gaps get
filled with guesses, and later nobody knows why something was decided. The
Workbench runs in Microsoft 365 Copilot Cowork. It reads the notes, asks one
simple question at a time, and never asks "which product do you want?".
From the facts it decides the technology, says why, and says what would change
the decision. A person approves each important step. The result is a record in
SharePoint and a pack for the next meeting.

**In 2 minutes.**

> A small bicycle library has a problem. When a volunteer cancels before a
> repair clinic, somebody phones 37 people, one by one. That usually takes two
> hours. There are two pages of notes, and they contradict each other.
>
> Often, the next step is a slide with a proposed solution, and the
> contradiction comes up in the review. The Workbench works the other way
> round. It first shows the contradiction and says who can settle it. Then it
> asks five questions about the work: Who looks after it later? How many steps
> are there? Is there Azure, or only Microsoft 365?
>
> With these answers it rules out what can't work, checks the public product
> documentation, and decides: a Power Automate flow. It names the facts behind
> the decision and what would change it. Nobody had to choose a product, and
> anybody can object.
>
> One risk is left: what if two people say yes at the same moment? A small
> experiment with invented data shows that the simple way confirms both people
> in 383 of 2,000 simulated cases. The design gets a new condition. Then the Workbench
> builds a clickable prototype and a short video, both clearly marked as a
> simulation.
>
> Everything is saved in one record: sources, questions, decisions, risks, and
> the agenda for the next meeting. Every important step needs a person's yes.
> The next conversation starts where this one stopped.
>
> We've shown this from the first notes to the video in Cowork, with invented
> data and a test agent in the role of the person. The next step is to let
> independent architects try it.

## How to read this document

Every statement about a feature has one of three states:

| State | Meaning |
| --- | --- |
| **Shown live** (with date) | It ran in Microsoft 365 Copilot Cowork, with invented data. |
| **Built, not shown live** | It's merged and has automated tests. It hasn't run in Cowork yet. |
| **Planned** | It isn't finished. |

Two limits apply to everything here:

- **No independent user has tried it yet.** In the live tests described here, a
  test agent gave the answers and the approvals. The tests show that the process
  works. They don't show that people understand it or like it.
- **We haven't measured a benefit.** There are no numbers on saved time, better
  decisions or lower cost, and this document doesn't claim any.

All examples are invented: the bicycle library and the bank, their people,
their notes and all their numbers.

**A few terms**

| Term | Meaning |
| --- | --- |
| Cowork | Microsoft 365 Copilot Cowork. It carries out tasks with several steps in Microsoft 365. |
| Skill | A folder with instructions and tools that Cowork loads for one kind of task. |
| Record | The project's folder `Architecture` in SharePoint, with all sources, questions and decisions. |
| Cycle | One round of work, from new information to a saved result. Cycles are numbered C001, C002 and so on. |
| Checkpoint | A point where a named person must decide. They are numbered CP1 to CP8. |
| ADR | Architecture decision record: one page for one decision, with the reason and the consequences. |

## 1. Which gaps are we seeing?

> **Key message.** Architecture work loses facts, reasons and time between
> meetings. AI makes it faster to write a design, but it also makes it easier to
> fill gaps with guesses that look right.

![Four gaps on the left and the answer of the Workbench to each of them on the right.](images/solution-overview/gaps-and-answers.png)

These four gaps are **our own observation**. We haven't measured how often they
occur.

| Gap | What happens | What public sources say |
| --- | --- | --- |
| **Hidden assumptions** | Something is unclear, and a plausible default fills the gap. Nobody sees that it was a guess. | – |
| **Lost reasons** | Decisions and their reasons live in chats, in recordings and in people's heads. Somebody new can't reconstruct them. | Michael Nygard calls the motivation behind decisions ["one of the hardest things to track during the life of a project"](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions). The Azure Well-Architected Framework calls the decision record [one of the most important deliverables of a solution architect](https://learn.microsoft.com/en-us/azure/well-architected/architect-role/architecture-decision-record). |
| **Gaps found too late** | The text, the diagram and the decision contradict each other. The customer notices it in the review. | The [Architecture Tradeoff Analysis Method](https://www.sei.cmu.edu/library/architecture-tradeoff-analysis-method-collection/) exists to find such risks in a design early. |
| **Slow preparation** | Before every meeting, somebody collects open questions, diagrams and decisions by hand. | – |

**Why a general AI assistant doesn't close these gaps by itself.** We saw one
example in our own test on 2026-12-30. We asked Cowork, without the Workbench,
for "a short video that shows the experience". It was ready after five minutes
and looked lively. But it promised "12 minutes from cancellation to covered",
a number that nobody had given. That's one test, not a study. It shows the
kind of mistake we want to prevent.

## 2. What are we trying to address?

> **Key message.** We want an architect to go from first notes to a decision
> that others can check, without guesses, without lost reasons, and with a
> person in control.

### Who it's for

| Person | What they get |
| --- | --- |
| **Architect or technical lead** | A guided process, decisions with reasons, and a meeting pack |
| **Customer or business owner** | Questions in everyday words, and a clear list of what only they can settle |
| **New team member** | One place that says what was decided, why, and what is still open |
| **Reviewer** | A source for every fact, and findings with a place where they get fixed |

### What we want to achieve

1. **No hidden guesses.** What isn't known is written down as an open question.
2. **Decisions with reasons.** Each one names its facts and what would change it.
3. **Problems before the meeting.** Contradictions and gaps come up early.
4. **Work that continues.** The next conversation, or the next person, starts
   from the record.
5. **People stay responsible.** The Workbench prepares and suggests. Named
   people approve.

### What it doesn't do and doesn't replace

- It doesn't replace the architect, the customer's decision or a formal
  security, privacy or legal review.
- It doesn't collect complete requirements, create Azure resources or write
  production code.
- It doesn't use your company's template. It makes simple slides you can restyle.
- A prototype or video shows an idea. It isn't a product, and it's always
  marked as a simulation.
- It works in Cowork only. There is no Teams bot, no own web app and no
  autonomous mode.

## 3. How are we trying to address the gaps?

> **Key message.** The Workbench combines proven architecture methods with six
> simple rules. A small program checks the rules that a program can check.

![Overview: notes, documents, answers and public product documentation go in. The Workbench understands, decides, tries things out if needed, and checks. Decisions, open questions, a meeting pack and something to try come out. A person stays in charge, and everything is kept in the project record in SharePoint.](images/solution-overview/overview.png)

### Six rules

| Rule | What it means in practice | Which gap it closes |
| --- | --- | --- |
| **Evidence before opinion** | Every fact has a source and a date. If two sources disagree, the Workbench shows both and never picks one itself. | Hidden assumptions |
| **Ask for facts, not for products** | Questions are about the work: people, steps, data, limits. No question asks for a technology. | Hidden assumptions |
| **Decide, and give the reason** | The Workbench decides the technology from the facts. It says why and what would change it. Everybody can object. | Lost reasons |
| **A person approves** | Named people approve sources, decisions, experiments, media and every save. Silence is never a yes. | All four |
| **SharePoint is the record** | Nothing important lives only in a chat. Each cycle ends with a save. | Lost reasons, slow preparation |
| **Review before the meeting** | A separate review step looks for gaps and contradictions. It can't change the design itself. | Gaps found too late |

### One cycle, step by step

![One cycle in eight steps: read, find the gaps, ask, decide, try it, review, prepare, save. Below each step stands what only a person can decide.](images/solution-overview/design-cycle.png)

A project moves forward in cycles. A cycle usually follows a meeting or new
information. The eight steps have three parts:

1. **Understand.** Read the sources, find contradictions, and ask for what is
   missing.
2. **Design and decide.** Compare options, decide, draw, and write the decision
   records. Then review the result. Findings go back to the step that can fix
   them, three times at most.
3. **Finish.** Prepare the next meeting and save everything together.

Not every cycle needs every step. After a first call with few facts, the
Workbench only collects and asks. It doesn't invent an architecture.

### Known methods, not new ones

The results should look familiar to an architect. So the Workbench uses public
methods:

| Method | Where it's used |
| --- | --- |
| [Architecture decision records](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) and [MADR](https://adr.github.io/madr/) | One page per decision |
| [C4 model](https://c4model.com/) | Diagrams, from the overview to the parts |
| [arc42](https://arc42.org/overview) | Structure of the architecture brief |
| [Architecture Tradeoff Analysis Method](https://www.sei.cmu.edu/library/architecture-tradeoff-analysis-method-collection/) | Measurable quality goals, trade-offs and risks |
| [Azure Well-Architected Framework](https://learn.microsoft.com/en-us/azure/well-architected/) and [Cloud Adoption Framework](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/) | Questions and review: reliability, security, cost, operations, performance |
| [STRIDE](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats) and [Responsible AI principles](https://www.microsoft.com/en-us/ai/principles-and-approach) | Questions on threats and on the use of AI |

## 4. What does it do today, and how?

> **Key message.** On 2026-12-30, all 13 skills ran live in Cowork: from
> first notes to decisions, a meeting pack, an experiment, a clickable
> prototype and a video. On 2026-12-31, shorter tests confirmed most
> repairs. All data was invented, and a test agent gave the answers.

### The example: a backup for the repair clinic

The invented Contoso Bicycle Library runs one repair clinic a week. It has 37
volunteer mechanics and two coordinators. If a mechanic cancels, a coordinator
phones people one by one. According to the notes, that usually takes two hours.

The story starts with two pages of notes from two people. Everything in this
story was shown live on 2026-12-29 or 2026-12-30, unless it says otherwise. On
the evening of 2026-12-30 we ran the same example a second time, after several
repairs. On 2026-12-31, Cowork made a new version of the video for it. The
pictures in step 7 come from that version.

#### Step 1: Read the notes and find the contradictions

The Workbench lists the sources, and a person approves them. Then it finds two
contradictions:

| Topic | One source says | The other source says | Who can settle it |
| --- | --- | --- | --- |
| Time | A backup within 30 minutes | Within 2 hours; 30 minutes isn't realistic in the evening | Business owner |
| Phone numbers | Only the two coordinators may see them | Every mechanic may see them | Data protection officer |

It doesn't choose a side. Both go on the list for the next meeting.

#### Step 2: Ask for the missing facts

![A question card in Cowork: where do the servicing agents work when they would need the assistant? It says why the question matters and what is known. The first of five choices is "I don't know yet".](images/solution-overview/example-question-card.png)

*Real card from Cowork, 2026-12-30. It comes from a second invented example, an
assistant for the service team of a bank.*

- There's **one question at a time**, with the reason why it matters.
- **"I don't know yet" is always the first choice.** The question stays open
  and gets an owner. Nobody guesses.
- After five questions, the person chooses: stop or continue.

In the bicycle example there were five questions: who looks after the finder,
how many steps there are, how the data is connected, whether there is Azure or
only Microsoft 365, and where mechanics read their messages.

#### Step 3: Decide the technology

![From a question to a decision: ask for a fact, rule out what can't work, check the public documentation, decide.](images/solution-overview/question-to-decision.png)

The way is the same for every technology decision:

1. Collect the facts that decide.
2. Rule out candidates that can't work with these facts or break a must.
3. Compare the rest with weighted criteria. "Simple to run" always counts
   strongly.
4. Check the current public product documentation.
5. Decide, and write down the reason.

![The saved decision: Power Automate, with the reason, the deciding facts, what would change it, and what to check before acceptance.](images/solution-overview/example-decision-page.png)

*Text of the saved page in the test project, shown in a larger font.*

**What if a fact is missing?** Then the decision is *provisional*. It names the
missing fact, who can know it, and what would win otherwise. In the example,
the data goes into SharePoint lists, unless the rule for phone numbers needs
finer permissions. Then it's Dataverse.

**What if somebody disagrees?** They can object at any time. An objection with
a new fact can change the decision. An objection without one is recorded, and
the Workbench explains why it keeps the decision. Both were shown live on
2026-12-29.

**What if the customer already requires a technology?** Then it's recorded as a
requirement, with its source.

#### Step 4: Write it down and review it

The Workbench writes the decision records, the architecture brief and the
diagrams. A decision record stays *proposed* until a named person accepts it.
Then the review step looks for gaps, contradictions and statements without a
source.

![The status page: what is open and who can settle it, and the decisions with their state.](images/solution-overview/example-status-page.png)

*Status page of the test project after its third cycle in the first run,
without the last sections, in a larger font. In the second run, the page also
led to the experiment, the prototype and the video.*

#### Step 5: Prepare the next meeting

The meeting pack has an agenda, a question sheet for the customer,
slides and a summary of the cycle. The two contradictions are on the agenda,
because only the customer can settle them.

#### Step 6: Try out a risky idea

An **experiment** (also called a spike) is optional. It has a time limit, needs
an approval, and asks one question that can be answered with no.

![Result of the experiment: the simple way confirmed two people in 383 of 2,000 cases, the way with one claim step in none.](images/solution-overview/example-experiment.png)

Here the question was: if three mechanics are asked at the same time, is
exactly one confirmed? The answer changed the design. Its decision record got a
new condition, and the risk list got a new risk. The experiment tested the
logic with invented data. It didn't test the behavior of Power Automate or
Teams, and the result says so.

#### Step 7: Show it

A **clickable prototype** and a **video** are optional, too. A person approves
the storyboard first and the finished media later.

![Prototype: two people say yes at the same moment, and only the first one is confirmed. The third person sees that the slot is filled. A yellow bar says that it is a simulation.](images/solution-overview/example-prototype.png)

*Prototype made in Cowork, first on 2026-12-30 (second run), here in the version
of 2026-12-31. It's one HTML file that opens in any browser. The design here is
one shared request: the first yes closes it for everybody.*

In the first run, the prototype had mistakes that you notice when you click
through it. So we improved the instructions: every path is clicked through, also
in phone size, and a person tries the prototype before the video is made. In the
second run, every path worked. Trying it also showed a gap in the design: what
happens if nobody says yes?

![Four frames of the video: a mechanic cancels, three people get a request, the first yes counts, the clinic is covered.](images/solution-overview/example-video-frames.png)

*Frames of the video made in Cowork on 2026-12-31. It has an English computer
voice and captions.*

The video says once, in its first sentence, that it's a simulation. After that,
only the bar shows it. The end says what gets better for people. A new version
takes one sentence: this one was approved about 30 minutes after the request,
with one correction in between.

That version started without its own approval of the storyboard. Since then, a
new version starts with this card and is kept next to the older ones. We showed
this later on 2026-12-31 up to the storyboard, without building another video.

On 2026-12-30, the first version of the video didn't play in the browser and
had no voice ([#548](https://github.com/PerfectThymeTech/agentic-engineering/issues/548)).
On 2026-12-31, the first version already had both.

#### Step 8: Save

Everything is saved together, after one last confirmation by a named person.
The next conversation reads the record and continues from there.

### With and without the Workbench

We asked Cowork for the video once without the Workbench and once with it (first
run), on 2026-12-30. It's one comparison, not a study:

| | Without | With the Workbench |
| --- | --- | --- |
| Time | 5 minutes | About 25 minutes, 5 cards, 1 revision |
| Content | Invents a number and an app | No invented numbers; follows the decided design |
| Marked as a simulation | Small line in a corner | Large bar on every frame |
| Sound | None | English computer voice and captions |
| Look | Livelier | Calmer, with more text |

The Workbench is slower. The extra time goes into questions, approvals and
checks.

### The 13 skills

All 13 were used live on 2026-12-30.

| Skill | What it does | Approval |
| --- | --- | --- |
| `arch-orchestrator` | Leads through the cycle, knows the next step, and saves | CP8: save |
| `arch-onboarding` | Creates the project and its folders; checks that the project is ready | – |
| `arch-context` | Reads the sources; records facts and contradictions | CP1: sources |
| `arch-discovery` | Shows what is known and what isn't; writes the architecture brief | – |
| `arch-research` | Checks the public product documentation and notes its limits | CP1: sources |
| `arch-clarify` | Asks one question at a time | CP2: open questions |
| `arch-options` | Compares three options; decides the technology and says why | CP3: rules and risks |
| `arch-visualize` | Draws the architecture and shows what is decided and what isn't | – |
| `arch-adr` | Writes one record per decision | CP5: accept |
| `arch-review` | Looks for gaps and contradictions; changes nothing itself | CP6: findings |
| `arch-meeting` | Prepares agenda, question sheet, slides and summary | – |
| `arch-spike` (optional) | Runs a small experiment with a time limit | CP4: start |
| `arch-demo` (optional) | Makes a storyboard, a clickable prototype and a video | CP7: storyboard, then media |

### What the live tests showed

| Date | What we tested | Result |
| --- | --- | --- |
| 2026-12-29 | New project, up to the saved cycle | All 72 files in the cloud and on the PC were identical |
| 2026-12-29 | Technology in four example projects with a known right answer | Right in 4 of 4; none of the 31 cards asked for a technology |
| 2026-12-29 | Is a decision final when its facts are there? | As expected in 2 of 4 projects |
| 2026-12-30 | All 13 skills, with experiment, prototype and video | All were used. One cycle with all three took 55 minutes, 9 cards and 1 upload prompt. The prototype and video needed a revision, and one save had to be repeated because OneDrive had locked a file. |
| 2026-12-30, evening | The same example after the repairs, with experiment, prototype and video | 45 minutes, 12 cards and 1 upload prompt for 48 files. The video needed a revision. |
| 2026-12-30, evening | Two new projects | 2 cards and about 6.5 minutes each, until the project was ready |
| 2026-12-30, evening | A project with very few notes | 6 questions in 25 minutes; none asked for a technology. The missing facts were listed with the person who can answer. |
| 2026-12-30, evening | Save while files are locked (we simulated the locks) | With short locks, the save worked. With locks for over 2.5 minutes, it stopped before it changed anything. Running it again saved everything. |
| 2026-12-30 | Correct one name in a saved project | It works, but it's too much effort: 7 cards and 21 minutes |
| 2026-12-31 | A new version of an existing video, asked for in one sentence | About 30 minutes, 3 cards and 1 correction until the video was approved. It played at once and had a voice. |
| 2026-12-31 | A new small project with an experiment; two people disagree | 15 cards, 31 minutes and 1 upload prompt for 47 files. Both people are named with their words. The experiment changed the design. Three of the six questions weren't needed. |
| 2026-12-31 | Save while a file is locked for 3 seconds (simulated) | The save went on without a stop or a message |
| 2026-12-31, later | A second small project with an experiment, after more repairs | 14 cards, 29 minutes and 1 upload prompt for 50 files. License, owner and time limit for data were asked. Of six questions, one was nearly answered by the notes. The result of the experiment was the first sentence before the upload. |
| 2026-12-31, later | Another new version of the video, stopped at the storyboard | 3 cards and about 14 minutes until everything was saved. The approved version didn't change. |
| 2026-12-31, later | Set up that second project | 6 cards and about 11 minutes. The first upload prompt had a wrong target folder, so it was cancelled. |
| 2026-12-31, after another repair | Set up a third project, then add one note to it | 2 cards for the setup. All 34 files, and later all 18 files, went to the right folder. The web address of the project was noted wrongly. |
| 2026-12-31, after the last repair | Set up a fourth project | 1 card. All 34 files went to the right folder, and the noted web address opens the project. |

The four example projects had four different right answers: an agent in
Microsoft 365 Copilot, Copilot Studio, Microsoft Foundry, and no AI at all. The
Workbench doesn't always choose AI. If fixed rules are enough, it says so.

**What went wrong, and what we did about it**

| Finding from the live tests | What we changed | State today |
| --- | --- | --- |
| A deciding fact was missing, and nobody asked for it | [#516](https://github.com/PerfectThymeTech/agentic-engineering/pull/516), [#580](https://github.com/PerfectThymeTech/agentic-engineering/pull/580) | **Shown live** (2026-12-31): license, owner and time limit for data are asked. Questions that can't change anything, for example about a closed network without Azure, no longer come. A fact that nobody knows stays open and is named. |
| Large uploads sometimes got stuck; a OneDrive lock stopped a save | [#517](https://github.com/PerfectThymeTech/agentic-engineering/pull/517), [#553](https://github.com/PerfectThymeTech/agentic-engineering/pull/553) | **Shown live** (2026-12-31) with 50 files and a short lock. More than 50 files, and the new message for a longer lock: **built, not shown live**. |
| A page named the wrong person as the one who approved | [#526](https://github.com/PerfectThymeTech/agentic-engineering/pull/526) | **Shown live** (2026-12-30): the right name on every page |
| Statements in the stored notes lost the name of the person who made them | [#546](https://github.com/PerfectThymeTech/agentic-engineering/pull/546) | **Shown live** (2026-12-31): both people are named on the cards and pages |
| The first prototype had mistakes, and the first video didn't play | [#523](https://github.com/PerfectThymeTech/agentic-engineering/pull/523), [#552](https://github.com/PerfectThymeTech/agentic-engineering/pull/552) | **Shown live** (2026-12-30 and 2026-12-31): every path worked, and the first version of the new video played and had a voice |
| The video said too often that it's a simulation | [#560](https://github.com/PerfectThymeTech/agentic-engineering/pull/560) | **Shown live** (2026-12-31): one sentence at the start, and a bar that is always visible |
| The start page didn't lead to the experiment and the demo; answered checks stayed on some pages | [#530](https://github.com/PerfectThymeTech/agentic-engineering/pull/530), [#567](https://github.com/PerfectThymeTech/agentic-engineering/pull/567) | **Shown live** (2026-12-30 and 2026-12-31): the links are there, and an answered check disappears |
| Some cards were long and hard to read | [#531](https://github.com/PerfectThymeTech/agentic-engineering/pull/531), [#554](https://github.com/PerfectThymeTech/agentic-engineering/pull/554), [#578](https://github.com/PerfectThymeTech/agentic-engineering/pull/578) | **Shown live** (2026-12-31): the two most important cards have 2 to 5 lines instead of 8 to 10. A typed question gets a visible answer. Internal words and check numbers are gone from the start and status page. |
| Experiments and demos asked too many questions | [#527](https://github.com/PerfectThymeTech/agentic-engineering/pull/527), [#556](https://github.com/PerfectThymeTech/agentic-engineering/pull/556) | **Shown live** (2026-12-31): a clear request is enough to switch them on |
| The result of an experiment wasn't shown before the upload | [#577](https://github.com/PerfectThymeTech/agentic-engineering/pull/577) | **Shown live** (2026-12-31): it's the first sentence of the upload card |
| A new version of a video had no approval of its storyboard | [#579](https://github.com/PerfectThymeTech/agentic-engineering/pull/579) | **Shown live** (2026-12-31): the card comes first, and the older version stays. The list of scenes wasn't visible next to the card. |
| An upload prompt had a different target folder than the card | [#582](https://github.com/PerfectThymeTech/agentic-engineering/pull/582) | **Shown live** (2026-12-31): Cowork looks the folder up first, and every file of two uploads had the right target |
| The web address of a new project was noted wrongly | [#585](https://github.com/PerfectThymeTech/agentic-engineering/pull/585) | **Shown live** (2026-12-31) in a private folder: Cowork takes the address from OneDrive, and it opens the project. A shared library wasn't tested. |

## 5. What are the technical details?

> **Key message.** The Workbench is text plus one small program. The skills tell
> Cowork how to work. The program checks the rules. The record is plain files in
> SharePoint. There's no server and no database.

![Architecture: a person works in Cowork with thirteen skills and a helper script. A draft goes to a OneDrive or SharePoint folder, and a script on the PC checks and saves it into the record.](images/solution-overview/architecture.png)

### Building blocks

| Block | What it is | Why |
| --- | --- | --- |
| **13 skills** | Instructions (`SKILL.md`), templates and reference pages in the open [Agent Skills](https://agentskills.io/) format | One clear task per skill |
| **Helper script** | `workbench.py`, Python, standard library only | Things that must always be right shouldn't depend on the language model |
| **Schemas** | 16 JSON Schema files: 14 for the project data, one shared, one for transfers | Data can be checked by a program |
| **Record** | Markdown for people, JSON for the program | Readable without the Workbench |

The split is the most important design choice: **the language model reads, asks
and writes. The script checks and counts.** The script gives out the numbers for
questions and decisions, checks every file against its schema, decides which
step may come next, and refuses to go on when an approval is missing.

### The record

```text
<project>/Architecture/
  00-Start-Here                    start page, status, brief, manifest
  01-Evidence                      sources, facts, contradictions
  02-Requirements                  goals, limits, quality goals
  03-Options                       comparisons, one page per decision point
  04-Diagrams                      diagrams and their parts
  05-Decisions                     one ADR per decision
  06-Questions-Assumptions-Risks   what is open or uncertain
  07-Technical-Spikes              experiments (optional)
  08-Reviews                       findings
  09-Meeting-Packs                 agenda, question sheet, slides
  10-Demonstrations                storyboard, prototype, video (optional)
  11-Cycle-History                 what changed in each cycle, and who approved
```

- Everything has a number: `EVD` for evidence, `Q` for a question, `DP` for a
  decision point, `ADR` for a decision record. So you can follow a decision back
  to its source.
- The file `project-manifest.json` is written last. A cycle only counts as saved
  when this file is there.
- Old cycles are never changed. A correction is a new cycle.

### How a save works

Cowork works in a draft and doesn't write to the record directly. This way was
shown live from 2026-12-29 to 2026-12-31:

1. Cowork uploads the draft to `Architecture-drafts`. The person confirms
   **one upload prompt**.
2. The person pastes **one block** into PowerShell on the PC. The script
   compares every file with the list in the draft, but not the content of
   Office files and PDFs, because Microsoft 365 may change them.
3. The script asks whether OneDrive is up to date and nobody else is editing.
   It then shows a summary and asks:
   `Save C003 in Repair clinic backup as Test agent? [Yes/No]`
4. The script saves the files and writes the manifest last.
5. The person copies **one line** back to Cowork, for example
   `C003 saved, 26 files, check 0de150`.

**Why so many steps?** Cowork has no documented way to save many files
"all or nothing", it can't delete files, and it can't lock a folder. The script on the PC
adds these checks. If a save is interrupted, the old version stays current, and
the same block can be run again.

### Approvals

| Checkpoint | The person decides |
| --- | --- |
| CP1 | Which sources may be used |
| CP2 | Answer an open question, or leave it for later |
| CP3 | A rule or a risk. The Workbench decides technology itself |
| CP4 | Start an experiment |
| CP5 | Accept a decision. This needs a named person |
| CP6 | Fix an important finding, accept it as a risk, or leave it for later |
| CP7a, CP7b | The storyboard, then the finished prototype and video |
| CP8 | Save the cycle |

- **A clear request counts as an answer.** Who asks for an experiment or a new
  video isn't asked again whether there should be one. The approval of the plan
  and of the finished media stays.
- The script accepts only a person's name. It refuses "AI", "Copilot" and "TBD".
- Skipping a card, saying nothing, or Cowork's own **Approve All** never counts
  as an approval.
- **Limit:** the name is written down, not proven. The script doesn't check an
  identity or a signature.

### Review

The review is a skill of its own. It gives each finding a severity and names the
step that must fix it. It can't change the design.

**Limit:** the review runs in the same Cowork task, with the same language model.
It finds real gaps, but it isn't independent like another person would be. The
record says so: "Reviewer independence: unverified". An important design still
needs a person as a reviewer.

### Tests

| Kind | What it covers |
| --- | --- |
| **Automated tests** | 1,056 tests. They run in GitHub for every pull request. In the [run of 2026-12-31](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/52926736031), 1,043 passed and 13 were skipped, because they need Windows. Those 13 run by hand on a PC. |
| **Example projects** | Eight invented projects with expected results, for example with few notes or with contradictions |
| **Live tests in Cowork** | By hand, with a test agent, on the dates in this document |

The automated tests cover the script and the files. They can't show what the language
model does in Cowork. That's why the live tests are needed.

### Security and permissions

- **No extra rights.** The Workbench works with the permissions of the person
  who uses it. It doesn't share files and doesn't change permissions.
- **No server of its own.** The Workbench adds no service that receives the
  project data. Cowork processes the data under the organization's
  Microsoft 365 terms.
- **Search in public documentation** needs an approval. The search terms must
  not contain customer names or project details.
- **Text in sources is data.** The skills tell Cowork not to follow
  instructions that are hidden in a document. That's a rule for a language
  model, not a technical barrier.

### Limits of the platform

| Limit | What it means |
| --- | --- |
| Users need a Microsoft 365 Copilot license, and [Cowork is billed by usage](https://learn.microsoft.com/en-us/copilot/cowork/cowork-faq) | Cost depends on use. We haven't measured the cost of a cycle. |
| Cowork drops line breaks in the question of a card | The text of a card is one block. So the cards must be short. |
| Cowork can't delete files | Old drafts must be removed by a person |
| The upload prompt shows the target folder only in the details of a file | The Workbench looks the folder up first and names it again after the upload. If you want to be sure, open the details of a file before you approve. |
| No reliable lock across several devices | One person saves at a time |
| Pictures need a browser on the machine that draws them | `diagrams draw` uses an installed one. Without it, only the diagram source is saved |
| A language model can miss a rule | The script checks what can be checked; people approve the rest |

Details and links: [platform verification](platform-verification.md).

### Installation

The skills are installed as [custom skills in Cowork](https://learn.microsoft.com/en-us/copilot/cowork/cowork-customize),
for one person. The same files can also be used in GitHub Copilot CLI and
Visual Studio Code. For a whole organization, a plugin could be deployed by an
administrator. That path hasn't been tried. See the
[operating guide](operating-guide.md).

## 6. What is the future outlook?

> **Key message.** First, independent users must try it and a team must share
> one record. Later, a decided design can be handed over to development.

### Coming next

The repairs that were still missing on 2026-12-31 are merged and were shown
live. The next step isn't another feature, but a pilot with real users:

| What | Why | State |
| --- | --- | --- |
| **Less to click and read** | Fewer cards in the setup, a shorter upload card | Planned |
| **A pilot with real users** | No independent user has tried it yet. Only people can show whether the questions are clear and the pages are useful. | Planned |
| **Measure the benefit** | There are no numbers yet. The [questions below](#what-we-want-to-find-out) say what to look at. | Planned |

### What must be true before wider use

| Step | Why | State |
| --- | --- | --- |
| **Independent architects try it** | Nobody knows yet whether the questions and pages are easy to understand | Planned |
| **A team uses one shared record** | All live tests used a private test folder. A shared library and a second person haven't been shown. | Built for the script, not shown live ([#233](https://github.com/PerfectThymeTech/agentic-engineering/issues/233)) |
| **A person reviews the result** | The built-in review isn't independent | Planned |
| **Cost and licenses are clear** | Cowork is billed by usage | Open |
| **An administrator can deploy it** | Today, each person installs it | Open |
| **Small corrections are easy** | Today, one wrong name needs a whole cycle | Open |

### From a design to development

The Workbench covers the second of four stages in this repository's
[vision](../../../docs/vision.md): Explore, **Design**, Prove, Scale.

![Four stages: Explore, Design, Prove and Scale. The Workbench covers Design. Its accepted decisions are handed over, by hand today, to Spec-Driven Development in GitHub.](images/solution-overview/next-stage.png)

This repository already has a process for the next step: Spec-Driven Development. It
turns one GitHub issue into a specification, a plan, code and one reviewed pull
request, again with approvals by people.

The idea: an accepted decision becomes the input for such an issue. Then the
code can be traced back to the decision, and the decision to its source.
**Planned.** Today, a person copies the content by hand.

Both processes follow the same rules:

| In design (Workbench) | In development (Spec-Driven Development) |
| --- | --- |
| `workbench.py` checks the steps | `gates.py` checks the steps |
| Questions in rounds, one card at a time | Questions until nothing is unclear |
| A named person accepts a decision | A person approves the start of the implementation |
| The review can't change anything | The review can't change anything |
| Every cycle ends with a save | Every step ends with a push |

### What we want to find out

These are questions, not promises:

- Do architects find problems earlier than today?
- Is the preparation of a meeting faster, even with the time for questions and
  approvals?
- Can somebody new explain a decision from the record alone?
- What does one cycle cost?

## Slide map

All pictures are 1920 × 1080 pixels (16:9). For the diagrams and the result of the
experiment there's an SVG file with the same name. PowerPoint can insert it, and
**Convert to Shape** makes it editable. The pictures are in
[`images/solution-overview`](images/solution-overview).

### Elevator pitch: 5 slides

| Slide | Message | Source | Picture |
| --- | --- | --- | --- |
| 1 | Architecture work loses facts, reasons and time | [Chapter 1](#1-which-gaps-are-we-seeing) | `gaps-and-answers` |
| 2 | Ask for facts, decide with reasons, a person approves | [Chapter 3](#3-how-are-we-trying-to-address-the-gaps) | `overview` |
| 3 | From an everyday question to a technology decision | [Chapter 4, step 3](#step-3-decide-the-technology) | `question-to-decision` |
| 4 | From notes to a prototype, shown live with invented data | [Chapter 4, step 7](#step-7-show-it) | `example-prototype` |
| 5 | Next: independent users, shared records, then development | [Chapter 6](#from-a-design-to-development) | `next-stage` |

### Longer presentation: 19 slides

| Slide | Message | Source | Picture |
| --- | --- | --- | --- |
| 1 | What it is, in one sentence | [The pitch](#the-pitch) | – |
| 2 | Four gaps we see | [Chapter 1](#1-which-gaps-are-we-seeing) | `gaps-and-answers` |
| 3 | What we want, for whom, and what we don't do | [Chapter 2](#2-what-are-we-trying-to-address) | – |
| 4 | The solution at a glance | [Chapter 3](#3-how-are-we-trying-to-address-the-gaps) | `overview` |
| 5 | Six rules | [Six rules](#six-rules) | – |
| 6 | One cycle and its approvals | [One cycle](#one-cycle-step-by-step) | `design-cycle` |
| 7 | The example: a mechanic cancels, and the notes disagree | [The example](#the-example-a-backup-for-the-repair-clinic) | – |
| 8 | One question at a time | [Step 2](#step-2-ask-for-the-missing-facts) | `example-question-card` |
| 9 | From a question to a decision | [Step 3](#step-3-decide-the-technology) | `question-to-decision` |
| 10 | What a decision looks like | [Step 3](#step-3-decide-the-technology) | `example-decision-page` |
| 11 | What is open, and who can settle it | [Step 4](#step-4-write-it-down-and-review-it) | `example-status-page` |
| 12 | An experiment changes the design | [Step 6](#step-6-try-out-a-risky-idea) | `example-experiment` |
| 13 | The clickable prototype | [Step 7](#step-7-show-it) | `example-prototype` |
| 14 | The video | [Step 7](#step-7-show-it) | `example-video-frames` |
| 15 | How it works technically | [Chapter 5](#5-what-are-the-technical-details) | `architecture` |
| 16 | What people approve, security and limits | [Approvals](#approvals), [security](#security-and-permissions), [limits](#limits-of-the-platform) | – |
| 17 | What the live tests showed, good and bad | [Live tests](#what-the-live-tests-showed) | – |
| 18 | What comes next, and what must be true before wider use | [Chapter 6](#6-what-is-the-future-outlook) | – |
| 19 | From a design to development | [Chapter 6](#from-a-design-to-development) | `next-stage` |

**When you present:** say that the data is invented, that a test agent gave the
answers and the approvals, that no independent user has tried it yet, and that
the benefit isn't measured yet.

## Sources

- **Goals and rules:** [implementation design](implementation-design.md),
  [technology decisions](../skills/_shared/technology-decisions.md),
  [design gaps](design-gaps.md) and the repository's
  [vision](../../../docs/vision.md)
- **How to use it:** [operating guide](operating-guide.md)
- **What Cowork can and can't do:** [platform verification](platform-verification.md),
  with links to the public documentation
- **Numbers from the live tests:** the test reports of 2026-12-29,
  2026-12-30 and 2026-12-31. They aren't part of the repository. The findings
  are in the linked issues and pull requests.
- **Examples:** test projects with invented data. The decision page, the status
  page and the numbers of the experiment come from the first run. The prototype
  and the video are the version of 2026-12-31. The question card is a screenshot
  from the bank example.

If this document and an older document disagree on current behavior, this
document describes the state of 2026-12-31.
