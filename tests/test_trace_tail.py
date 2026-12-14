import json
from pathlib import Path

import pytest

from robotics_bench.trace_tail import analyze, main


def example(path: Path) -> Path:
    frames = [
        dict(tick=0, ms=2, stages={"Compute": 1.5}, scan="private"),
        dict(tick=1, ms=9, stages={"Mapping": 8}),
        dict(tick=2, ms=4, done="goal"),
    ]
    events = [
        dict(
            task=0,
            index=i,
            release_ns=i * 10**7,
            deadline_ns=(i + 1) * 10**7,
            start_ns=start * 10**6,
            finish_ns=finish * 10**6,
            dropped=False,
            missed=i < 2,
            overrun=i == 1,
        )
        for i, (start, finish) in enumerate([(7, 10), (11, 21), (21, 26)])
    ]
    summary = dict(
        samples=3,
        outcome="goal",
        misses=2,
        position_rmse=0.01,
        goal_error=0.1,
        min_clearance=0.2,
        handler_p99_ms=9,
        ready_p99_ms=11,
    )
    path.write_text(
        json.dumps(dict(mode="crossing", seed=4, frames=frames, timings=events, summary=summary))
    )
    return path


def test_attribution_and_boundary(tmp_path: Path) -> None:
    path = example(tmp_path / "a.json")
    report = analyze(path)
    assert (report["samples"], report["misses"], report["overruns"]) == (3, 2, 1)
    late, equal = report["ticks"]
    assert (late["tick"], late["largest"], late["slack_ms"]) == (1, "stage/Mapping", -1)
    assert equal["largest"] == "dispatch" and equal["missed"] and equal["slack_ms"] == 0
    assert equal["dispatch_ms"] == 7 and equal["callback_ms"] == 3
    assert equal["unaccounted_ms"] == 1.5 and equal["response_ms"] == 10
    tail = analyze(path, top=3)["ticks"][-1]
    assert tail["largest"] == "unaccounted" and tail["unaccounted_ms"] == 5
    assert tail["stages_ms"] == {} and not tail["missed"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("task", 1),
        ("start_ns", True),
        ("finish_ns", 0),
        ("missed", False),
        ("dropped", True),
        ("index", 2),
        ("deadline_ns", -1),
    ],
)
def test_invalid_timestamp_or_event(tmp_path: Path, field: str, value: object) -> None:
    path = example(tmp_path / "a.json")
    data = json.loads(path.read_bytes())
    data["timings"][0][field] = value
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        analyze(path)


@pytest.mark.parametrize("stage", [float("nan"), -1, True, 2.5])
def test_invalid_partition(tmp_path: Path, stage: object) -> None:
    path = example(tmp_path / "a.json")
    data = json.loads(path.read_bytes())
    data["frames"][0]["stages"]["Compute"] = stage
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        analyze(path)


def test_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = example(tmp_path / "a.json")
    monkeypatch.setattr("sys.argv", ["trace_tail", str(path), "--top", "1"])
    main()
    raw = capsys.readouterr().out
    assert "private" not in raw
    assert len(json.loads(raw)[0]["ticks"]) == 1
    data = json.loads(path.read_bytes())
    data["summary"]["misses"] = 1
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Miss count"):
        analyze(path)
    data["timings"] = []
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="paced"):
        analyze(path)
