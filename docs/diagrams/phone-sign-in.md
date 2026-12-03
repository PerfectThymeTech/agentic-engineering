# Sign in from your phone

Copilot runs in a codespace and drives a visible Chromium window on a virtual
desktop. You steer the session from GitHub Mobile and open the desktop in your
phone's browser to sign in. Details are in [the guide](../phone-sign-in.md).

```mermaid
flowchart LR
    subgraph Phone["📱 Your phone"]
        GM["GitHub Mobile<br/>Copilot session"]
        BR["Mobile browser<br/>desktop link"]
    end
    GH["GitHub<br/>remote control"]
    PF["Private port 6080<br/>GitHub sign-in"]
    subgraph CS["Codespace"]
        TM["tmux<br/>copilot-remote.sh"]
        CLI["Copilot CLI"]
        MCP["Playwright MCP"]
        CH["Chromium<br/>(headed)"]
        PRO[("Browser profile<br/>outside the repo")]
        DESK["Virtual desktop :1"]
        NV["noVNC<br/>desktop password"]
    end
    APP["Web app<br/>under test"]

    GM <--> GH <--> CLI
    TM --> CLI --> MCP --> CH
    CH --- PRO
    CH --> APP
    CH --> DESK --> NV
    BR --> PF --> NV
```

## The sign-in handoff

```mermaid
sequenceDiagram
    actor You as You (phone)
    participant M as GitHub Mobile
    participant C as Copilot CLI
    participant B as Chromium on the desktop
    participant N as noVNC in the phone browser
    C->>B: Open the page under test
    B-->>C: Sign-in page
    C->>M: "Sign-in needed: open <desktop link>, then reply continue"
    You->>N: Open the link, enter the desktop password
    N->>B: Sign in and complete MFA
    You->>M: continue
    M->>C: continue
    C->>B: Snapshot: signed in, keep testing
```
