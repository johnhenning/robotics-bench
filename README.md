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

## Paced SLAM

Use robotics_bench.timing.read_slam on a run's release.csv. It scores
each pose against the next release, including equality as a miss, and
omits the unbounded tail from the count. All callbacks contribute to the
percentiles. Dispatch includes queued work and wakeup delay. Service is
callback entry through online pose availability. The older deadlines()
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
