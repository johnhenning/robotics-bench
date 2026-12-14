"""Inspect deadline misses and callback overruns in paced navigation.py logs."""

import argparse
import json
from math import fsum, isfinite
from pathlib import Path
from typing import Any

from .tracking import load_trial

Row = dict[str, Any]


def _duration(value: object) -> float:
    if (
        not isinstance(value, (float, int))
        or isinstance(value, bool)
        or not isfinite(value)
        or value < 0
    ):
        raise ValueError("Expected a finite nonnegative duration")
    return float(value)


def _ns(value: object) -> int:
    if type(value) is not int or not 0 <= value < 2**63:
        raise ValueError("Invalid nanosecond timestamp")
    return value


def _partition(frame: Row, event: Row, tick: int) -> Row:
    release, deadline, start, finish = (
        _ns(event.get(key)) for key in ("release_ns", "deadline_ns", "start_ns", "finish_ns")
    )
    if (
        not release <= start <= finish
        or deadline <= release
        or type(event.get("index")) is not int
        or event["index"] != tick
        or type(event.get("task")) is not int
        or event["task"] != 0
        or event.get("dropped") is not False
        or event.get("missed") is not (finish >= deadline)
        or type(event.get("overrun")) is not bool
    ):
        raise ValueError(f"Invalid navigation event at tick {tick}")
    stages = frame.get("stages", {})
    if not isinstance(stages, dict):
        raise ValueError("Expected a stage timing map")
    durations = {key: _duration(value) for key, value in stages.items()}
    callback = (finish - start) / 1e6
    handler = _duration(frame.get("ms"))
    measured = fsum(durations.values())
    # Allow one nanosecond for conversion of the recorded durations to milliseconds.
    if measured > handler + 1e-6 or handler > callback + 1e-6:
        raise ValueError(f"Overlapping or inconsistent timings at tick {tick}")
    dispatch = (start - release) / 1e6
    unaccounted = max(0.0, callback - measured)
    components = {"dispatch": dispatch, "unaccounted": unaccounted}
    components.update({f"stage/{k}": v for k, v in durations.items()})
    return dict(
        tick=tick,
        missed=event["missed"],
        overrun=event["overrun"],
        slack_ms=(deadline - finish) / 1e6,
        response_ms=(finish - release) / 1e6,
        dispatch_ms=dispatch,
        callback_ms=callback,
        stages_ms=durations,
        unaccounted_ms=unaccounted,
        largest=max(components, key=lambda key: components[key]),
    )


def analyze(path: Path, *, top: int | None = None) -> Row:
    """Return every miss/overrun, or the top N smallest deadline margins across all ticks."""
    if top is not None and (type(top) is not int or top < 1):
        raise ValueError("Expected a positive top count")
    record, summary = load_trial(path)
    events = record["timings"]
    if not events:
        raise ValueError("Need a paced navigation log")
    rows = []
    previous_release = previous_finish = -1
    for i, (frame, event) in enumerate(zip(record["frames"], events, strict=True)):
        if not isinstance(event, dict):
            raise ValueError("Expected timing objects")
        rows.append(_partition(frame, event, i))
        if event["release_ns"] <= previous_release or event["start_ns"] < previous_finish:
            raise ValueError("Need ordered releases and serial callbacks")
        previous_release, previous_finish = event["release_ns"], event["finish_ns"]
    if sum(r["missed"] for r in rows) != summary["metrics"]["misses"]:
        raise ValueError("Miss count disagrees with trace")
    rows.sort(key=lambda r: r["slack_ms"])
    return dict(
        config=summary["config"],
        samples=len(rows),
        misses=summary["metrics"]["misses"],
        overruns=sum(r["overrun"] for r in rows),
        ticks=rows[:top] if top else [r for r in rows if r["missed"] or r["overrun"]],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--top", type=int, help="Show N smallest deadline margins per trial")
    args = parser.parse_args()
    results = []
    for path in args.logs:
        try:
            results.append(analyze(path, top=args.top))
        except (ValueError, OSError, OverflowError) as exc:
            parser.error(f"{path.name}: {exc}")
    print(json.dumps(results, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
