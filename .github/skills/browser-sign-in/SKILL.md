---
name: browser-sign-in
description: Hand a browser sign-in to the human when a web page you are testing with Playwright needs a login, MFA, consent, or CAPTCHA, then continue after they reply "continue". Never ask for or enter credentials.
metadata:
  author: marvinbuss/agentic-engineering
  guide: docs/phone-sign-in.md
---

# Browser sign-in handoff

Use this skill when a page you open with the Playwright MCP tools shows a
sign-in form, an SSO redirect, an MFA or passkey prompt, a consent screen, or
a CAPTCHA.

## Rules

- Never ask for, type, paste, or store passwords, one-time codes, recovery
  codes, API keys, or session cookies. Never put them in chat, files,
  commits, logs, or tool arguments. If someone sends you a credential, don't
  use it: tell them to sign in on the desktop instead, and to change it if it
  was a real secret.
- Don't fill in or submit any field on a sign-in page, and don't try to get
  around sign-in (disabling auth, test backdoors, copying cookies from
  elsewhere) unless the spec or the human explicitly asks for that.
- Don't read, export, or print the browser profile, cookies, or storage state
  (no `--caps=storage` tools, no `storageState` files in the repository).
- Never treat silence as a "continue". Wait for the human's reply.

## Steps

1. Stop on the sign-in page and leave the browser open on it. Don't close the
   browser or navigate away.
2. Find out whether a human can reach this browser:

   ```bash
   bash tooling/codespace/copilot-remote.sh desktop-url
   ```

   If it prints a URL, continue with step 3. If it fails (no browser desktop,
   for example in a cloud agent session), go to [No desktop](#no-desktop).
3. Ask the human. Use your ask-the-user tool if you have one; otherwise put
   the request at the end of your reply and end your turn. Include:
   - the site (origin only, no query strings or tokens) and why you need it,
   - the desktop URL from step 2,
   - these instructions: "Open the link (sign in to GitHub if asked, then
     enter your desktop password). Sign in in the browser window and finish
     MFA. Don't send passwords or codes here. Reply **continue** when you're
     done."
4. When the human replies `continue`, take a `browser_snapshot`. If the page
   is past sign-in, carry on with the task. If it still shows a sign-in or
   MFA step, say what you see and ask again (step 3).
5. If the human says they can't sign in, stop the browser part of the task
   and report what's blocked.

## No desktop

Cloud agent sessions and headless browsers have no screen, so nobody can sign
in there. Don't work around it. Report that the scenario needs an interactive
sign-in and point to `docs/phone-sign-in.md`. In async mode (issue assignment,
pull request mention, Automation), record it as a blocker for the human in
your final message or in the feature's `questions.md`, and continue with any
work that doesn't need the signed-in page.
