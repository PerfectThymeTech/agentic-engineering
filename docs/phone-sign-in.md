# Sign in to web apps from your phone

When Copilot tests a web page with Playwright and the page needs a login,
someone has to sign in, often with MFA. Copilot must never see your password,
so you sign in yourself, then tell Copilot to continue. This guide sets that up
so you can do it from a phone.

Cloud agent sessions can't do this. They run Playwright headless, with no
screen for you to look at, so there's nothing to sign in to. Instead, you run
the Copilot CLI in a codespace that has a small virtual desktop. You steer
the CLI from GitHub Mobile and open the desktop in your phone's browser to
sign in. See the [diagram](diagrams/phone-sign-in.md).

## How it works

| Piece | What it does | Where it's configured |
| --- | --- | --- |
| Codespace | Runs everything. You can create and start it from a phone browser | `.devcontainer/` |
| Copilot CLI with remote control | You steer the session from GitHub Mobile or GitHub.com | `remoteSessions` in `~/.copilot/settings.json`, set by `tooling/codespace/post-create.sh` |
| tmux | Keeps the CLI running when you close the terminal or the browser tab; resumes the same conversation | `tooling/codespace/copilot-remote.sh` |
| Virtual desktop (`desktop-lite`) | A Fluxbox desktop on display `:1`, served by noVNC on port 6080 with a password | `.devcontainer/devcontainer.json` |
| Playwright MCP | Opens a visible Chromium window on that desktop, with a persistent profile stored outside the repository | `tooling/codespace/playwright-mcp/`, passed with `--additional-mcp-config` |
| `browser-sign-in` skill | Tells Copilot to stop on sign-in pages, send you the desktop link, and wait for `continue` | `.github/skills/browser-sign-in/` |

## One-time setup

1. **Choose a desktop password.** On GitHub, go to **Settings** →
   **Codespaces** → **Codespaces secrets** → **New secret**. Name it
   `DESKTOP_VNC_PASSWORD`, enter a password, and give it access to this
   repository. VNC uses only the first 8 characters, so make those count.
   Without the secret, a random password is generated, and you have to run
   `tooling/codespace/copilot-remote.sh desktop-password` in a terminal to
   see it, which is awkward on a phone.
2. **Lengthen the idle timeout.** On the same settings page, set **Default
   idle timeout** to 240 minutes, the maximum. Shorter timeouts stop the
   codespace while you're away.
3. **Check the remote control policy.** If your Copilot seat comes from an
   organization or enterprise, an owner must set the *Store local sessions in
   the Cloud* policy to **View and control**. It's unconfigured (off) by
   default.
4. **Install GitHub Mobile** and sign in with the same account you use for the
   codespace.

## Start a session from your phone

1. In your phone's browser, open [github.com/codespaces](https://github.com/codespaces),
   select **New codespace**, and pick this repository and your branch. Or
   start an existing codespace. It opens VS Code in the browser.
2. The first time, wait for the creation log to finish. It installs Chromium
   and the Playwright MCP server, which takes a few minutes.
3. Open a terminal (**☰** → **Terminal** → **New Terminal**) and run:

   ```bash
   tooling/codespace/copilot-remote.sh
   ```

   It starts the session in tmux (or attaches to the one that started with
   the codespace) and prints the desktop URL. The first time only:
   - Answer the folder trust prompt. Choose **Yes, and remember this folder**.
   - If the CLI says you aren't signed in, run `/login` and follow the device
     code flow on your phone. A stored login takes precedence over the
     codespace's own `GITHUB_TOKEN`.
   - Run `/remote` and check that remote control is **On**. If it isn't, run
     `/environments`, select **Incoming connections**, turn on **Accept
     remote connections**, and then run `/remote on`.
4. Switch to GitHub Mobile → **Copilot** → **Agent sessions** and open the
   session. You can close the browser tab; the session keeps running.

Next time, starting the codespace is enough: the session starts on its own and
resumes the same conversation. To start it yourself instead, add a
Codespaces secret `COPILOT_REMOTE_AUTOSTART` with the value `false`.

## When Copilot asks you to sign in

1. Copilot stops on the sign-in page and sends you a link like
   `https://<codespace>-6080.app.github.dev/vnc.html?autoconnect=true&resize=scale&reconnect=true`.
2. Open the link in your phone's browser. Sign in to GitHub if asked (the port
   is private to you), then enter your desktop password.
3. In the Chromium window, sign in and complete MFA.
4. Back in GitHub Mobile, reply `continue`. Copilot checks the page and goes on
   testing.

The browser profile keeps you signed in across sessions and codespace
restarts, until the site's own session expires.

### Typing on a phone

- Turn the phone sideways. The desktop is scaled to fit the screen.
- Open the noVNC side bar (the tab on the left edge) and tap the keyboard
  button to bring up the on-screen keyboard. **Extra keys** has Ctrl, Alt,
  Tab, and Esc.
- Your phone's password manager can't fill fields inside the desktop. Type
  the password, or copy it into the side bar's **Clipboard** box and paste it
  in Chromium with Ctrl+V. Clear the box afterwards: anything in the desktop's
  clipboard is readable inside the codespace, including by Copilot.
- If your authenticator app is on the same phone, switch to it for the code,
  then come back to the browser tab.

## Commands

All commands run from the repository root, as
`tooling/codespace/copilot-remote.sh <command>`.

| Command | What it does |
| --- | --- |
| `start` (default) | Starts or resumes the session in tmux and attaches. Add `--detach` to leave it in the background |
| `attach` | Attaches the terminal. Detach with Ctrl+B, then D |
| `status` | Shows the session, whether the desktop is password protected, and the desktop URL |
| `stop` | Stops the session. `start` resumes the same conversation |
| `new` | Starts a new conversation |
| `desktop-url` | Prints the desktop URL. Copilot uses it in the sign-in request |
| `desktop-password` | Prints the generated desktop password, if you didn't set the secret |
| `reset-browser` | Deletes the browser profile, which signs Copilot's browser out of everything. Stop the session first |

To pass extra options to `copilot`, set `COPILOT_REMOTE_ARGS`. For example,
`COPILOT_REMOTE_ARGS="--allow-tool=playwright"` stops the CLI from asking
permission for every browser action, which saves a lot of taps. Leave it unset
if you want to approve each action.

## Limits and security

- **The codespace must be running.** Remote control and the desktop work only
  while the codespace runs. It stops after the idle timeout (at most 4
  hours) and always after 12 hours. Typing and terminal output reset the idle
  timer; steering from GitHub Mobile might not. Start it again from
  [github.com/codespaces](https://github.com/codespaces); the session resumes.
- **Keep port 6080 private.** It's private by default, so only you can open it
  after signing in to GitHub. Never make it public or visible to your
  organization: the desktop shows a browser that is signed in to your apps.
- **Don't use the default VNC password.** The `desktop-lite` feature's default
  is `vscode`. The start script replaces it every time the codespace starts,
  with your secret or a generated password, and `status` warns you if the
  desktop ever runs without one. The password keeps other people out, not
  Copilot, which runs in the same codespace. Don't reuse a password you use
  anywhere else.
- **Copilot can use whatever the browser is signed in to**, and can read the
  profile on disk. Sign in with test accounts that have only the access the
  tests need, not your personal or admin accounts. Chromium is configured
  never to save passwords or autofill data, or to sign in to a browser
  account. Run `reset-browser` when you're done.
- **Never send passwords or codes in the chat.** Session messages are stored
  on GitHub. Copilot is instructed never to ask for them.
- **Remote control limits.** Slash commands don't work from GitHub Mobile, so
  run them in the terminal. Only your account can see or steer the session.
- **Rebuilds start over.** Rebuilding the codespace keeps the repository but
  clears the CLI login, the browser profile, and the generated password.
- **Cost.** Codespaces bills for running time and storage. Stop the codespace
  when you're done.

## Alternative: the codespace as a custom environment

Copilot can also use a codespace as a *custom environment*: the
`ghcr.io/github/copilot-host/copilotd` dev container feature registers the
codespace with your account, and a client that supports custom environments
can then run sessions in it, waking the codespace when it connects
([docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/create-a-custom-environment)).
Because the sessions run in the codespace, they'd have the same desktop and
browser, and you wouldn't need tmux.

This repository doesn't turn it on yet, because it isn't confirmed that GitHub
Mobile lists custom environments, which is the whole point here. To try it,
add `"ghcr.io/github/copilot-host/copilotd:0": {}` to the features in
`.devcontainer/devcontainer.json`, rebuild, and look for the codespace under
**Environments** in your client. Sign-in to the client needs a token with the
`codespace` scope. Host logs are in `/workspaces/.copilotd/logs/copilotd.log`.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| The session doesn't appear in GitHub Mobile | Run `status`, then `attach` and `/remote`. Check the policy in [setup](#one-time-setup) step 3 |
| The desktop link shows an error or doesn't load | The codespace is stopped, or the port isn't forwarded yet. Start the codespace or open it in the browser once, then check the **Ports** panel for 6080 |
| noVNC says "Authentication failure" | Only the first 8 characters of the password count. After you change the secret, restart the codespace |
| The desktop is empty | Copilot hasn't opened the browser yet, or closed it. Ask it to open the page again |
| `status` says the desktop runs without a password | `VNC_PASSWORD` is missing from `containerEnv`. Fix `.devcontainer/devcontainer.json` and rebuild |
| "Playwright MCP isn't installed" | Run `bash tooling/codespace/post-create.sh` |
| The browser profile is "in use" | Another session uses it. Run `stop`, or close the other session |
