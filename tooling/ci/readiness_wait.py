"""Observe one reserved author session outside the per-PR sweep queue."""

import os
import time

import notify
import triage_sweep
from ci_recovery_github import GitHub, _id, _transport
from readiness_github import ReadinessStore, trusted_environment, watch_idle

WAIT_SECONDS = 300
POLL_SECONDS = 30


def main() -> None:
    env = os.environ
    if not env.get("READINESS") or not trusted_environment():
        return
    api = GitHub(env["GITHUB_REPOSITORY"], _transport(env["GH_TOKEN"]), triage_sweep,
                 timeout=WAIT_SECONDS, blocked_users=env.get("BLOCKED_USERS", ""))
    try:
        repo = api.request([f"repos/{api.repo}"])
        if repo["default_branch"] != env["DEFAULT_BRANCH"]:
            return
        store = ReadinessStore(api, _id(repo["id"]), int(env["PR"]))
        while (started := time.monotonic()) < api.deadline:
            if watch_idle(store, env["READINESS"], int(env["GITHUB_RUN_ID"]),
                          env["DEFAULT_BRANCH"], env["CHECKOUT_SHA"]):
                if time.monotonic() < api.deadline:
                    with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                        print("idle=true", file=output)
                return
            delay = min(started + POLL_SECONDS, api.deadline) - time.monotonic()
            if delay > 0:
                time.sleep(delay)
    except notify.REVIEW_READ_ERRORS:
        print("Could not confirm this session is idle; leaving readiness to ordinary recovery.")


if __name__ == "__main__":
    main()
