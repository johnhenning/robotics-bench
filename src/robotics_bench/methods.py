"""Compare queue policies on the same synthetic bursty sensor stream."""

from functools import partial
from random import Random
from typing import Any

from robolab_methods import Method, serve

from .timing import _percentile, deadlines


def _ages(costs: list[int], period: int, budget: int, policy: str) -> list[float | None]:
    """Return acquisition-to-ready milliseconds or None for a dropped sample."""
    ages: list[float | None] = []
    ready = 0
    for i, cost in enumerate(costs):
        release = i * period
        start = max(ready, release)
        # All costs are positive. A sample at the budget cannot finish on time.
        if (policy == "drop-stale" and start - release >= budget) or (
            policy == "latest" and i + 1 < len(costs) and start >= release + period
        ):
            ages.append(None)
            continue
        ready = start + cost
        ages.append(ready - release)
    return ages


def _run(seed: int, config: dict[str, Any], *, policy: str) -> dict[str, Any]:
    defaults = {"samples": 300, "period_ms": 33, "budget_ms": 50}
    if config.keys() - defaults.keys():
        raise ValueError("Expected only samples, period_ms and budget_ms")
    options = defaults | config
    for key, value in options.items():
        if type(value) is not int or not 1 <= value <= 10000:
            raise ValueError(f"{key} must be an integer in [1, 10000]")
    rng = Random(seed)
    # Bursts add 80 ms of service to 10% of frames in expectation.
    costs = [rng.randint(10, 30) + 80 * (rng.random() < 0.1) for _ in range(options["samples"])]
    period, budget = options["period_ms"], options["budget_ms"]
    ages = _ages(costs, period, budget, policy)
    score = deadlines(ages, budget)
    complete = sorted(age for age in ages if age is not None)
    busy = sum(cost for age, cost in zip(ages, costs, strict=True) if age is not None)
    return {
        "clock": "simulated",
        "metrics": {
            "samples": score["total"],
            "offered_ms": sum(costs),
            "busy_ms": busy,
            "dropped": len(costs) - len(complete),
            "late": score["late"],
            "longest_late_streak": score["longest"],
            "on_time_fraction": 1 - score["late"] / score["total"],
            "completed_p50_ms": _percentile(complete, 0.5),
            "completed_p99_ms": _percentile(complete, 0.99),
        },
    }


def methods() -> list[Method]:
    return [
        Method("fifo", "Process every frame in acquisition order", partial(_run, policy="fifo")),
        Method("latest", "Keep only the newest waiting frame", partial(_run, policy="latest")),
        Method(
            "drop-stale",
            "Skip frames already at the age budget",
            partial(_run, policy="drop-stale"),
        ),
    ]


def main() -> None:
    serve("robotics-bench", methods())
