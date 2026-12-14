import json

import pytest

from robotics_bench.methods import _ages, methods
from robotics_bench.timing import deadlines


def test_burst_and_inclusive_deadline() -> None:
    costs = [30, 5, 5, 5]
    assert _ages(costs, 10, 20, "fifo") == [30, 25, 20, 15]
    assert _ages(costs, 10, 20, "latest") == [30, None, None, 5]
    assert _ages(costs, 10, 20, "drop-stale") == [30, None, 15, 10]
    assert deadlines(_ages(costs, 10, 20, "fifo"), 20)["late"] == 2


def test_same_workload_and_distinct_outcomes() -> None:
    costs, drops = set(), set()
    for method in methods():
        result = method.run(41, {})
        assert result == method.run(41, {})
        json.dumps(result, allow_nan=False)
        m = result["metrics"]
        assert 0 <= m["dropped"] <= m["late"] <= m["samples"]
        assert m["completed_p50_ms"] <= m["completed_p99_ms"]
        costs.add(m["offered_ms"])
        drops.add(m["dropped"])
    assert len(costs) == 1 and len(drops) == 3


def test_one_frame_and_invalid_options() -> None:
    for method in methods():
        short = method.run(0, {"samples": 1, "budget_ms": 1})["metrics"]
        assert short["late"] == 1 and short["dropped"] == 0
        for invalid in ({"samples": False}, {"period_ms": 0}, {"budget_ms": 10001}, {"extra": 1}):
            with pytest.raises(ValueError):
                method.run(0, invalid)
