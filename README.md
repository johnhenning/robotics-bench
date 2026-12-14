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

Import `robotics_bench` from Python 3.14. See [the executable examples](tests/test_baseline.py).
The [integration project](https://github.com/johnhenning/robotics-lab) coordinates
the stack. Keep the package usable without sibling checkouts. Research use only.

## Paced SLAM

Use robotics_bench.timing.read_slam on a run's release.csv. It scores
each pose against the next release, including equality as a miss, and
omits the unbounded tail from the count. All callbacks contribute to the
percentiles. Dispatch includes queued work and wakeup delay. Service is
callback entry through online pose availability. The package exports
`robotics_bench.timing.deadlines` as `robotics_bench.deadlines`. This
function uses a fixed inclusive budget. Keep these conventions separate.

## Archive manifests

The offline CLI accepts the SLAM lake's `catalog/available.csv` schema.
The [dataset review](DATASETS.md) records acquisition limits and priorities.
Inspect the example registry, then verify an existing local copy in place.

```sh
uv run --no-sync python -m robotics_bench.datasets manifests/tum.csv
uv run --no-sync python -m robotics_bench.datasets manifests/tum.csv \
  tum_rgbd/freiburg1/freiburg1_xyz --verify ../slam-lab/data/tum/freiburg1_xyz.tgz
```

Use a trusted manifest with a reviewed source, exact byte count and SHA-256.
The manifest's relative path is informational. The cache uses only the digest.
With a key and no action the CLI verifies an existing cache entry under
`data/sha256`. Use `--root DIR` to choose a different private cache.
Use `--cache FILE` to import a copy. Cache admission checks available
space and publishes through a hard link on the same filesystem. Failed
transfers and digest mismatches leave existing entries untouched.

After confirming license, access and storage, `--fetch --license-reviewed`
allows one public HTTPS request on cache miss. The flag records operator
intent for this invocation and cannot establish eligibility. Redirects,
authenticated resources and query strings are unsupported. Use the official
provider workflow and verify the resulting file locally for gated sources.
No extraction or model input selection occurs. Keep reference data separate
from sensor inputs when preparing trials.

## Offline navigation comparisons

Use complete JSON trials from `robotics-lab/examples/navigation.py`. Browser
snapshot files have a different schema. Supply a new output directory and
one or more distinct logs. The default writes only `comparison.json` and
does not import tracking SDKs.

```sh
uv run --locked python -m robotics_bench.tracking reports/comparison \
  ../robotics-lab/reports/run-01/changed-41.json \
  ../robotics-lab/reports/run-01/traffic-41.json
```

Each row includes the input SHA-256, scenario, seed, outcome, pacing,
and available controller and run identifiers. Only selected summary
metrics are exported. Position RMSE, goal error and clearance are metres.
Timing percentiles are milliseconds. Deadline counts and release-to-ready
latency appear only for paced trials. Compare like scenarios and pacing
for regressions. These values come from the recorded summary.

To use either backend, include its matching uv extra and CLI flag.
For both together, run the following command.

```sh
uv run --locked --extra wandb --extra mlflow python -m robotics_bench.tracking \
  reports/tracked ../robotics-lab/reports/run-01/*.json --wandb --mlflow
```

The [W&B SDK](https://docs.wandb.ai/models/ref/python/functions/init)
runs in offline mode with a local helper process. It writes under
`wandb/wandb/offline-run-*` in the output directory.
MLflow uses a local SQLite database at `mlflow/runs.db` with
[telemetry disabled](https://mlflow.org/docs/latest/community/usage-tracking/).
Each backend runs with a fresh home directory and an explicit environment.
No authentication, tracking server or sync command is needed. Treat all
SDK files as private, including logs and installed-package metadata.
If a backend fails, the comparison and partial local exports may remain.
Retry with a fresh output directory.

## Trace deadline misses

Inspect one or more paced, single-lane navigation logs without a tracking SDK.

```sh
uv run --locked python -m robotics_bench.trace_tail ../robotics-lab/reports/run-01/*.json
```

The JSON array follows input order and identifies each log by SHA-256.
Each report lists all misses and reported callback budget overruns, ordered
by ascending deadline slack. Add `--top 5` to select the five smallest
margins per trial across all ticks, including on-time samples. Counts always
cover the full trace. The CLI checks timing order, frame alignment, reported
miss flags and totals. It rejects dropped events because a dropped callback
has no corresponding navigation frame.

- Response equals dispatch delay plus callback duration.
- Callback duration equals the sum of named stages plus unaccounted time.
  This residual includes work outside the instrumented handler. For logs
  without stage timings the entire callback is unaccounted.
- Zero or negative slack means a miss. An overrun can still finish on time.
- `largest` identifies the largest of dispatch delay, individual stages and
  the residual. These are wall times. Scheduling stalls can inflate any
  interval, so profile repeatable outliers before assigning a root cause.

## Compare sensor queue policies

```sh
uv run --locked robotics-bench methods
uv run --locked robotics-bench run --method latest --seed 41
uv run --locked robotics-bench compare --methods fifo latest drop-stale --seed 41
```

A simulated serial worker takes 10–30 ms per frame, with an independent
10% chance of an extra 80 ms stall. Every policy sees the same seeded costs.
FIFO processes every frame. Latest replaces waiting frames when a newer
frame arrives. Drop-stale discards a waiting frame once its age reaches
the budget. No policy interrupts a running job.

Pass a JSON file via `--config` with `samples` (default 300), `period_ms`
(33) or `budget_ms` (50). Each is an integer from 1 through 10000.
The fixed budget includes equality at completion. Drops count as late,
including in the longest streak. The latency percentiles use completed
frames only. Compare on-time fraction, drops and busy time together.
These are simulated service times, independent of the CLI's wall time.
