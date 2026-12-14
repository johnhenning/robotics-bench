from pathlib import Path

import pytest

from robotics_bench.timing import read_slam, summarize


def test_boundary_and_backlog(tmp_path: Path) -> None:
    path = tmp_path / "release.csv"
    path.write_text("release_s,callback_start_s,online_ready_s\n0,0,1\n1,1,4\n3,4,4.1\n5,5,6\n")
    result = read_slam(path)
    assert (result["missed"], result["deadlines"], result["longest"]) == (2, 3, 2)
    assert result["dispatch_max_ms"] == 1000
    assert result["ready_max_ms"] == 3000
    assert result["ready_p50_ms"] == pytest.approx(1050)
    assert result["ready_p95_ms"] == pytest.approx(2715)
    assert result["ready_p99_ms"] == pytest.approx(2943)


def test_bad_traces() -> None:
    for row in [(0.0, 1.0, 2.0), (0.5, 0.5, 0.7), (2.0, 3.0, 2.0), (2.0, 3.0, float("nan"))]:
        with pytest.raises(ValueError):
            summarize([(0.0, 0.0, 1.0), row])
