"""Optional SDK adapters. Called by tracking.export in a private output directory."""

import json
import sys
from importlib import import_module
from typing import Any


def mlflow(trials: list[dict[str, Any]]) -> None:
    uri = "sqlite:///runs.db"
    client = import_module("mlflow.tracking").MlflowClient(tracking_uri=uri, registry_uri=uri)
    experiment = client.create_experiment("robolab-navigation")
    for trial in trials:
        config = trial["config"]
        run = client.create_run(experiment, run_name=config["sha256"][:16])
        run_id = run.info.run_id
        try:
            for key, value in config.items():
                client.log_param(run_id, key, value)
            for key, value in trial["metrics"].items():
                client.log_metric(run_id, key, value)
        except Exception:
            client.set_terminated(run_id, status="FAILED")
            raise
        client.set_terminated(run_id)


def wandb(trials: list[dict[str, Any]]) -> None:
    sdk = import_module("wandb")
    settings = sdk.Settings(
        disable_git=True,
        disable_code=True,
        save_code=False,
        console="off",
        x_disable_stats=True,
        x_disable_meta=True,
        x_disable_machine_info=True,
        silent=True,
    )
    for trial in trials:
        config = trial["config"]
        with sdk.init(
            project="robolab-navigation",
            name=config["sha256"][:16],
            mode="offline",
            config=config,
            settings=settings,
        ) as run:
            if not run.offline:
                raise RuntimeError("Expected an offline W&B run")
            run.log(trial["metrics"])


if __name__ == "__main__":
    {"mlflow": mlflow, "wandb": wandb}[sys.argv[1]](json.load(sys.stdin))
