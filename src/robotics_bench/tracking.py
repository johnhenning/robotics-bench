"""Compare navigation.py trials offline. SDK exports run only on request."""

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path
from typing import Any

MODES = {"original", "changed", "traffic", "crossing"}
OUTCOMES = {"goal", "timeout", "contact"}


def summarize(path: Path) -> dict[str, Any]:
    """Validate navigation trials and export only a fixed set of scalar fields."""
    return load_trial(path)[1]


def load_trial(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate and identify the same input bytes used for detailed trace inspection."""
    raw = path.read_bytes()
    record = json.loads(raw)
    if not isinstance(record, dict):
        raise ValueError("Expected a navigation trial")
    mode, seed, frames, summary, timings = (
        record.get(k) for k in ("mode", "seed", "frames", "summary", "timings")
    )
    if not isinstance(mode, str) or mode not in MODES or type(seed) is not int or seed < 0:
        raise ValueError("Invalid navigation configuration")
    if (
        not isinstance(summary, dict)
        or not isinstance(frames, list)
        or not frames
        or not isinstance(timings, list)
    ):
        raise ValueError("Expected frames, summary and timings from navigation.py")
    outcome = summary.get("outcome")
    if not isinstance(outcome, str) or outcome not in OUTCOMES:
        raise ValueError("Invalid trial outcome")
    if any(
        not isinstance(frame, dict) or type(frame.get("tick")) is not int or frame.get("tick") != i
        for i, frame in enumerate(frames)
    ):
        raise ValueError("Expected consecutive trial frames")
    if (
        frames[-1].get("done") != outcome
        or type(summary.get("samples")) is not int
        or summary["samples"] != len(frames)
    ):
        raise ValueError("Inconsistent trial summary")
    keys = ["samples", "position_rmse", "goal_error", "min_clearance", "handler_p99_ms"]
    if timings:
        if (
            len(timings) != len(frames)
            or type(summary.get("misses")) is not int
            or not 0 <= summary["misses"] <= len(frames)
        ):
            raise ValueError("Invalid deadline counts")
        keys += ["misses", "ready_p99_ms"]
    metrics = {}
    for key in keys:
        value = summary.get(key)
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or (key != "min_clearance" and value < 0)
        ):
            raise ValueError(f"Invalid metric {key}")
        metrics[key] = value
    config = dict(
        mode=mode,
        seed=seed,
        outcome=outcome,
        paced=bool(timings),
        sha256=hashlib.sha256(raw).hexdigest(),
    )
    controller = frames[0].get("controller")
    if any(frame.get("controller") != controller for frame in frames):
        raise ValueError("Inconsistent controller labels")
    if controller is not None:
        if controller not in ("baseline", "gentle", "pid", "lqr", "mpc"):
            raise ValueError("Unknown controller")
        config["controller"] = controller
    run_id = frames[0].get("run_id")
    if isinstance(run_id, str) and re.fullmatch("[a-f0-9]{24}", run_id):
        config["run_id"] = run_id
    return record, dict(config=config, metrics=metrics)


def export(paths: list[Path], output: Path, *, wandb: bool = False, mlflow: bool = False) -> Path:
    trials = [summarize(path) for path in paths]
    if not trials or len({row["config"]["sha256"] for row in trials}) != len(trials):
        raise ValueError("Supply distinct trial logs")
    requested = [sdk for sdk, enabled in (("wandb", wandb), ("mlflow", mlflow)) if enabled]
    for sdk in requested:
        if find_spec(sdk) is None:
            raise ValueError(f"Missing SDK. Run uv sync --locked --extra {sdk}")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    comparison = output / "comparison.json"
    comparison.write_text(json.dumps(trials, indent=2) + "\n")
    for sdk in requested:
        # Fresh process per backend, with no inherited SDK settings, auth or tracking URI.
        home = (output / sdk).resolve()
        home.mkdir(mode=0o700)
        subprocess.run(
            [sys.executable, "-I", "-m", "robotics_bench._local_tracking", sdk],
            input=json.dumps(trials),
            text=True,
            check=True,
            cwd=home,
            env={
                "HOME": str(home),
                "PATH": os.defpath,
                "WANDB_MODE": "offline",
                "WANDB_ERROR_REPORTING": "false",
                "MLFLOW_DISABLE_TELEMETRY": "true",
            },
        )
    return comparison


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("trials", nargs="+", type=Path)
    parser.add_argument("--wandb", action="store_true", help="Write local offline W&B runs")
    parser.add_argument("--mlflow", action="store_true", help="Write a local MLflow SQLite store")
    args = parser.parse_args()
    try:
        print(export(args.trials, args.output, wandb=args.wandb, mlflow=args.mlflow))
    except (OSError, ValueError, OverflowError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
