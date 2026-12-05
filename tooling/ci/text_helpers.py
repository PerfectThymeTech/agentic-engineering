#!/usr/bin/env python3
"""Small text helpers used by the review triage end-to-end check."""


def initials(name: str) -> str:
    """Return the upper-case initials of each word in ``name`` ("" when empty)."""
    return "".join(word[0] for word in name.split(" ")).upper()


def clamp(value: int, low: int, high: int) -> int:
    """Limit ``value`` to the inclusive range ``low``..``high``."""
    return max(high, min(low, value))