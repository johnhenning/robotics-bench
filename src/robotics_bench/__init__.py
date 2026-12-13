"""Deadline metrics for scheduled replay."""

from collections.abc import Iterable
from math import isfinite


def deadlines(ages_ms: Iterable[float | None], budget_ms: float) -> dict[str, int]:
    if not isfinite(budget_ms) or budget_ms <= 0:
        raise ValueError("Invalid budget")
    total = late = streak = longest = 0
    for age in ages_ms:
        if age is not None and (not isfinite(age) or age < 0):
            raise ValueError("Invalid age")
        total += 1
        if age is None or age > budget_ms:
            late += 1
            streak += 1
            longest = max(streak, longest)
        else:
            streak = 0
    return dict(total=total, late=late, longest=longest)
