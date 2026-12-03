# Base image for the codespace. The tag and digest are pinned; Dependabot
# (`docker` ecosystem in .github/dependabot.yml) updates them together.
FROM mcr.microsoft.com/devcontainers/base:3.0.14-ubuntu24.04@sha256:88171bb581e19bbb45db77a16a3a5475e2f9ddce025b044c2e5a69a6a1e24fa1

# tmux keeps the remote-controlled Copilot CLI session alive when you close
# the terminal or the browser tab.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tmux \
    && rm -rf /var/lib/apt/lists/*

# Copilot can read the browser profile, so the browser must never store
# passwords, autofill data, or a signed-in browser account. Playwright's
# Chromium (Chrome for Testing) and Google Chrome read these policy folders.
RUN policy='{"PasswordManagerEnabled":false,"AutofillAddressEnabled":false,"AutofillCreditCardEnabled":false,"BrowserSignin":0,"SyncDisabled":true}' \
    && for dir in /etc/opt/chrome_for_testing/policies/managed /etc/opt/chrome/policies/managed; do \
         mkdir -p "$dir" && printf '%s\n' "$policy" > "$dir/agentic-codespace.json"; \
       done
