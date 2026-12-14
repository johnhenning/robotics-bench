import hashlib
import json
import sqlite3
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

import pytest

from robotics_bench.tracking import export, summarize


def trial(root: Path, seed: int = 41, paced: bool = False) -> Path:
    path = root / f"run-{seed}.json"
    summary = dict(
        outcome="goal",
        samples=1,
        goal_error=0.1,
        position_rmse=0.02,
        min_clearance=0.3,
        handler_p99_ms=4.2,
    )
    if paced:
        summary.update(misses=0, ready_p99_ms=6.5)
    path.write_text(
        json.dumps(
            dict(
                mode="crossing",
                seed=seed,
                frames=[dict(tick=0, done="goal", controller="gentle", scan="private-scan")],
                summary=summary,
                timings=[dict(missed=False)] if paced else [],
            )
        )
    )
    return path


def test_compare_without_sdk(tmp_path: Path) -> None:
    path = trial(tmp_path)
    output = tmp_path / "offline"
    with patch("robotics_bench.tracking.subprocess.run") as run:
        rows = json.loads(export([path, trial(tmp_path, 51, True)], output).read_text())
        run.assert_not_called()
    assert rows[0]["config"]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert rows[0]["config"]["controller"] == "gentle"
    assert "private-scan" not in str(rows)
    assert "misses" not in rows[0]["metrics"]
    assert rows[1]["metrics"]["ready_p99_ms"] == 6.5
    with pytest.raises(FileExistsError):
        export([path], output)
    with pytest.raises(ValueError, match="distinct"):
        export([path, path], tmp_path / "duplicate")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("misses", -1),
        ("samples", 2),
        ("outcome", "timeout"),
        ("handler_p99_ms", float("nan")),
        ("position_rmse", False),
    ],
)
def test_invalid_trial(tmp_path: Path, field: str, value: object) -> None:
    path = trial(tmp_path, paced=True)
    record = json.loads(path.read_text())
    record["summary"][field] = value
    path.write_text(json.dumps(record))
    with pytest.raises(ValueError):
        export([path], tmp_path / "refused")
    assert not (tmp_path / "refused").exists()


def test_no_inherited_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WANDB_MODE", "online")
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "https://example.invalid")
    with (
        patch("robotics_bench.tracking.find_spec"),
        patch("robotics_bench.tracking.subprocess.run") as run,
    ):
        export([trial(tmp_path)], tmp_path / "local", wandb=True, mlflow=True)
        assert run.call_count == 2
        for call in run.call_args_list:
            env = call.kwargs["env"]
            assert env["WANDB_MODE"] == "offline"
            assert env["MLFLOW_DISABLE_TELEMETRY"] == "true"
            assert "MLFLOW_TRACKING_URI" not in env
            assert "private-scan" not in call.kwargs["input"]


@pytest.mark.skipif(find_spec("wandb") is None, reason="Optional W&B SDK absent")
def test_real_wandb(tmp_path: Path) -> None:
    path = trial(tmp_path)
    export([path], tmp_path / "local", wandb=True)
    [record] = list((tmp_path / "local" / "wandb").glob("wandb/offline-run-*/*.wandb"))
    data = record.read_bytes()
    assert summarize(path)["config"]["sha256"].encode() in data
    assert b"handler_p99_ms" in data
    assert b"private-scan" not in data


@pytest.mark.skipif(find_spec("mlflow") is None, reason="Optional MLflow SDK absent")
def test_real_mlflow(tmp_path: Path) -> None:
    export([trial(tmp_path), trial(tmp_path, 52, True)], tmp_path / "local", mlflow=True)
    with sqlite3.connect(tmp_path / "local" / "mlflow" / "runs.db") as db:
        assert db.execute("SELECT COUNT(*) FROM runs WHERE status='FINISHED'").fetchone() == (2,)
        assert db.execute("SELECT value FROM metrics WHERE key='ready_p99_ms'").fetchall() == [
            (6.5,)
        ]


@pytest.mark.parametrize("controller", ["pid", "lqr", "mpc", "gentle", "baseline"])
def test_controller_identity(tmp_path: Path, controller: str) -> None:
    path = trial(tmp_path)
    record = json.loads(path.read_text())
    record["frames"][0]["controller"] = controller
    path.write_text(json.dumps(record))
    assert summarize(path)["config"]["controller"] == controller
    record["frames"].insert(
        0, dict(tick=0, controller="gentle" if controller != "gentle" else "pid")
    )
    record["frames"][1]["tick"] = 1
    record["summary"]["samples"] = 2
    path.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="Inconsistent controller"):
        summarize(path)
