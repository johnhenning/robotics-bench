"""Score host timestamps, without mixing device and scheduler clock epochs."""

import csv
from collections.abc import Iterable
from math import isfinite
from pathlib import Path


def _percentile(ordered: list[float], p: float) -> float:
    pos = (len(ordered) - 1) * p
    i = int(pos)
    return ordered[i] + (ordered[min(i + 1, len(ordered) - 1)] - ordered[i]) * (pos - i)


def summarize(rows: Iterable[tuple[float, float, float]]) -> dict[str, float]:
    """Ordered release, start, completion in seconds. Deadline is next release, exclusive."""
    trace = list(rows)
    if len(trace) < 2:
        raise ValueError("Need at least two releases")
    start_lag = []
    execution = []
    latency = []
    missed = longest = streak = 0
    for i, (release, start, finish) in enumerate(trace):
        if not all(map(isfinite, (release, start, finish))) or not 0 <= release <= start <= finish:
            raise ValueError("Invalid timestamps")
        if i:
            previous, _, ready = trace[i - 1]
            if release <= previous or start < ready:
                raise ValueError("Expected ordered releases and serial callbacks")
            if ready >= release:
                missed += 1
                streak += 1
                longest = max(longest, streak)
            else:
                streak = 0
        start_lag.append((start - release) * 1000)
        execution.append((finish - start) * 1000)
        latency.append((finish - release) * 1000)
    result: dict[str, float] = {"deadlines": len(trace) - 1, "missed": missed, "longest": longest}
    for key, values in [("dispatch", start_lag), ("service", execution), ("ready", latency)]:
        values.sort()
        for p in (50, 95, 99):
            result[f"{key}_p{p}_ms"] = _percentile(values, p / 100)
        result[f"{key}_max_ms"] = values[-1]
    return result


def read_slam(path: Path) -> dict[str, float]:
    with path.open(newline="") as source:
        return summarize(
            (float(row["release_s"]), float(row["callback_start_s"]), float(row["online_ready_s"]))
            for row in csv.DictReader(source)
        )


def deadlines(ages_ms: Iterable[float | None], budget_ms: float) -> dict[str, int]:
    """Score ages in milliseconds. Missing estimates are late, equality is on time."""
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
