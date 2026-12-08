# Implementation Plan: Vision and lifecycle documentation

**Spec**: [spec.md](spec.md) · **Issue**: #61

## Summary

Add `docs/vision.md` with the vision, the lifecycle processes, and the repository's role, plus a Mermaid lifecycle diagram and a hand-authored SVG detailed diagram with product icons. Link it from the README and `docs/process.md`. Documentation only (FR-008).

## Technical context

- Docs are Markdown under `docs/`; Mermaid diagrams already render on GitHub (`docs/diagrams/overview.md`).
- Baseline process: `docs/process.md` and `docs/diagrams/`.
- Tests: none for prose. Existing `python3 -m unittest discover -s tooling/tests` must still pass; no code changes.

## Constitution check

No conflicts: specification first (I), humans gate (II), simplicity (VII). No code, workflows, or secrets are touched.

## Design

1. **`docs/vision.md`** with sections: vision (the issue's bullets as a customer-to-delivery narrative), lifecycle stages table (stage, actor, tool, output), the technical process as the repository's SDD lifecycle running from any device and in cloud environments 24/7, the feedback loop, the repository's role (architecture design, technical MVP, production-grade), and icon credits (FR-001 to FR-003, FR-010).
2. **Mermaid lifecycle diagram** embedded in `vision.md` (FR-004). Rejected: a separate diagram file (the document should read on its own).
3. **Detailed diagram** `docs/diagrams/assets/lifecycle-detailed.svg`, hand-authored, embedding icons for the technical user, customer, Microsoft Teams, Microsoft Copilot or Cowork, GitHub Issues, GitHub Copilot agents, GitHub Actions, GitHub Mobile, and VS Code or Copilot CLI, covering every FR-006 element (FR-005, FR-006, FR-009, FR-011). The document adds a text description of each flow. Rejected: PNG (not diff-reviewable) and hot-linked icons (break offline and may change).
4. **Icons** stored in `docs/diagrams/assets/icons/`, official where licensing allows, unofficial otherwise, each credited with source and license in `vision.md` (FR-010). Rejected: emoji-only (does not meet the product icon requirement).
5. **Entry points**: add a row to the README documentation table and a link in the `docs/process.md` header list (FR-007).

## Risks

- Icon licensing: verify each icon's terms at implementation time and record them.
- The SVG must render on GitHub: use only embedded data or relative image references, no scripts.
