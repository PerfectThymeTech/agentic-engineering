---
applyTo: ".github/workflows/**,.github/actions/**"
---

# GitHub Actions workflows

- Pin every `uses:` reference to a full 40-character commit SHA, followed by
  the release tag as a comment:
  `uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`.
  Never use a tag (`@v7`) or a branch (`@main`).
- Resolve the SHA from the real release tag. Don't copy it from memory:
  `gh api repos/<owner>/<repo>/commits/<tag> --jq .sha`.
- Local actions (`./...`) are fine. Container images must use a digest:
  `docker://image@sha256:<digest>`.
- Dependabot (`.github/dependabot.yml`) updates the SHA and the version
  comment together. Keep the comment in `# vX.Y.Z` form so it can.
- The `Harness checks` job runs `tooling/ci/check_action_pins.py` and fails
  on any unpinned reference.
- Give each job the least `permissions` it needs and a `timeout-minutes`.
- The job in `copilot-setup-steps.yml` must stay named `copilot-setup-steps`.
