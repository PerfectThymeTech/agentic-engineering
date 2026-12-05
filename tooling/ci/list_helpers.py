#!/usr/bin/env python3
"""Small list helpers used by the review triage end-to-end check."""


def last_item(items: list) -> object | None:
    """Return the last element of ``items``, or ``None`` when it is empty."""
    if not items:
        return None
    return items[-1]


def average(values: list[float]) -> float:
    """Return the arithmetic mean of ``values``; 0.0 for an empty list."""
    if not values:
        return 0.0
    return sum(values) / len(values)