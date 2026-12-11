# Implementation Plan: Project stages in the vision

**Spec**: [spec.md](spec.md) · **Issue**: #111

## Summary

Extend `docs/vision.md` (feature #61) with four project stages, **Explore → Design → Prove → Scale** (renamed on 2026-12-11 at the user's direction from Scoping, Architecture design, MVP, and Production-grade system; boundaries, goals, and exit criteria unchanged). The two connected loops keep running in every stage, and the stages give them direction. Both existing loop diagrams gain a stage band (clarify round 1, Q1). Documentation only (FR-010).

## Technical context

- `docs/vision.md` has the Mermaid loop diagram (11 nodes, two subgraphs) and links `docs/diagrams/assets/lifecycle-detailed.svg` (1500×900, hand-written, inline icons, no external references).
- GitHub renders an SVG in Markdown as an image: no scripts and no external files.
- Tests: none for prose. `python3 -m unittest discover -s tooling/tests` must still pass.

## Constitution check

No conflicts. Specification first (I). Humans own decisions (II): stage transitions are a human decision (FR-005). Simplicity (VII): no new diagram, no tooling. No code, workflows, or secrets are touched.

## Design

### Stage model (shared by the text and both diagrams)

The stage content (goal, loop focus, outputs, exit criteria) is defined in FR-002 of [spec.md](spec.md); the text and diagrams use it word for word.

Rules (FR-005, FR-006, FR-011):

- The technical user and the customer decide together, in the customer lifecycle, when a project moves on. They check the exit criteria with evidence from the development cycle (merged work, open gaps). Agents never advance a stage.
- Stages run in order and are never skipped. The same joint decision may return a project to an earlier stage when gaps show that its exit criteria no longer hold.
- One GitHub milestone per stage. Issues are filed into the current stage's milestone, so the current stage shows on GitHub web and Mobile. This is a recommended practice only; no tooling.

### Artifacts

1. **`docs/vision.md`**:
   - Intro: name the four stages.
   - New section `## Four project stages` after "The vision": the stage table above, how the stages relate to the loops, the transition, return, and milestone rules, and a stage-by-stage note on what each loop does (FR-001 to FR-003, FR-005, FR-006, FR-011).
   - Rename the loop-diagram heading to "Two connected loops across four stages".
   - Update the Mermaid diagram, the detailed-diagram alt text and description, and the "A path to production" bullet (FR-007, FR-008).
   - Rename the loop tables' `Stage` column to `Step`, and "different stages" in the detailed-diagram text to "different steps", so "stage" means only a project stage (FR-007).
2. **Mermaid diagram** (FR-004, FR-006, SC-002):
   - Add a `Project stages` subgraph above the loops: `S1 --> S2 --> S3 --> S4`, each label the new name plus its familiar term on a second line (for example `3. Prove<br/>MVP`), and one unlabeled dashed return arrow `S4 -.-> S1` that spans the whole band (FR-006).
   - The band is not linked to the loops. Its title says "Both loops run in every stage" and explains the dashed arrow, and the diagram has `accTitle` and `accDescr`. That gives 11 + 4 = 15 nodes. Decision 2026-12-11 by @marvinbuss in PR #113 review (option A): tested in GitHub's renderer, any link from the band (labeled, invisible, to one loop, to both loops, or to a group wrapping both loops) places the band beside or below the loops, or turns the loops top to bottom. Only an unlinked band declared after the loops stays above two side-by-side loops.
   - Use only long-supported syntax. Rejected: a separate stages diagram (clarify round 1, Q1); a labeled or invisible link from the band to the loops (breaks the layout on GitHub, see above).
3. **Detailed SVG** `docs/diagrams/assets/lifecycle-detailed.svg` (FR-004, FR-008, FR-009):
   - Hand-edited, not regenerated.
   - Insert a stage band of four chevrons under the title, each with a number, the new stage name, its familiar term as a small subtitle (FR-001), and its goal. A small caption notes one GitHub milestone per stage. A green dashed return arrow runs under the whole band, from Scale back to Explore, labeled "back to an earlier stage (joint decision)". A caption reads "Both loops run in every stage; the stages give them direction."
   - Shift the existing loop content down with one `<g transform="translate(0,N)">`, so the accepted #61 layout stays as it is. Grow the canvas height to match.
   - Update `<title>` and `<desc>`. Replace the footer sentence with one that matches the stages.
   - Rejected: a full redraw (the user accepted the #61 layout); hot-linked or new third-party icons (the stages need no product icon).
4. **README** documentation row: name the four stages (FR-007).
5. **Verification** (not committed):
   - Render both diagrams to PNG locally and on GitHub. Check by eye that the stages read left to right above both loops.
   - Count nodes (at most 15 each). Parse the SVG as XML.
   - Search `README.md` and `docs/` for the stage names (SC-004).
   - Walk through the 20 stage items (SC-001).

### Revision 2026-12-11: rename to Explore, Design, Prove, Scale

- **Text.** Replace every stage name in `docs/vision.md` and the README with the new names. Artifacts keep their words ("a working MVP", "a production system"). In the stages table, each stage cell shows the new name in bold with the familiar term as a subtitle on a second line (for example `**Prove**<br>MVP`): scoping, architecture, MVP, production-grade system. Rejected: a separate "Familiar term" column (it makes the table wider on a phone; analyze pass 4, A2). Milestones use the new names only. The "A path to production" bullet and the intro use the new names.
- **Mermaid flat row.** On GitHub the band rendered as a staircase, because the dashed return edge `S4 -.-> S1` takes part in the layout. Try, in order, and check each on GitHub:
  1. Declare the return edge last in the diagram, outside the band's forward chain.
  2. Reverse its declaration (`S1 <-.- S4`), so the layout sees a forward edge and only the arrowhead points back.
  If neither gives a flat row, keep the best variant and state the renderer limitation in the report.
  Result (tested in GitHub's renderer with six variants): edge position and direction don't matter; the edge label does. GitHub lays a labeled edge out as an extra box between ranks, which pushes Design and Prove down. An unlabeled `S4 -.-> S1` gives a near-flat row (the ends sit a few pixels higher). Decision: unlabeled arrow, meaning in the band title (FR-006, clarification 2026-12-11). Rejected: an extra hidden node to route the arrow (it breaks SC-002's 15-node limit); switching the whole diagram to the ELK renderer (support on GitHub is uncertain, and it would change the #61 loop layout).
- **SVG chevrons.** The names are short now, so each chevron shows the number, the name in large type (at least 36 px for phone readability), the familiar term as a subtitle, and the goal. The geometry, return arrow, and captions stay.

## Risks

- The Mermaid layout with a third subgraph may place the band beside the loops instead of above them. Check the render on GitHub; keep the band unlinked and declared after the loops.
- The SVG gets taller; it must still read on GitHub Mobile. Keep the band's text at least 14 px.