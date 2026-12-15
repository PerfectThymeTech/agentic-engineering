"""Offline policy for post-convergence SDD CI recovery."""

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    retries: int
    repairs: int


def _limit(env: Mapping[str, str], name: str, maximum: int) -> int:
    value = env.get(name, "")
    if value == "":
        return maximum
    if value not in tuple(str(i) for i in range(maximum + 1)):
        raise ValueError(f"{name} must be an integer from 0 to {maximum}")
    return int(value)


def parse_settings(env: Mapping[str, str]) -> Settings | None:
    """Return effective limits, or None when the repository hasn't opted in."""
    if env.get("AGENTIC_WORKFLOWS") != "on" or env.get("SDD_AUTO_FIX_CI") != "on":
        return None
    retries = _limit(env, "SDD_CI_RETRIES", 1)
    repairs = _limit(env, "SDD_CI_FIX_ROUNDS", 3)
    return Settings(retries, repairs if retries else 0)
