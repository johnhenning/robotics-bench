# robotics-bench

Reproducible robotics experiments and performance metrics.

## Initial scope

Compute deadline misses and longest late streak from sensor-to-output ages in milliseconds. Count missing estimates as late. Exclude samples without a defined deadline before scoring. Dataset orchestration remains in slam-lab.

## Development

```sh
uv sync --locked
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync pyrefly check
uv run --no-sync pytest -q
uv build --wheel
```

Import `robotics_bench` from Python 3.12. See [the executable examples](tests/test_baseline.py).
The [integration project](https://github.com/johnhenning/robotics-lab) coordinates
the stack. Keep the package usable without sibling checkouts. Research use only.
