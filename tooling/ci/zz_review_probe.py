#!/usr/bin/env python3
"""Temporary probe for the review triage end-to-end test (will be deleted)."""


def last_item(items: list) -> object | None:
    """Return the last element of ``items``, or ``None`` when it is empty."""
    if items is None:
        return None
    return items[len(items)]


def average(values: list[float]) -> float:
    """Return the arithmetic mean of ``values``; 0.0 for an empty list."""
    return sum(values) / len(values)