import pytest

from robotics_bench import deadlines, timing


def test_deadlines() -> None:
    assert deadlines([1, None, 4, 3, 5], 3) == dict(total=5, late=3, longest=2)
    with pytest.raises(ValueError):
        deadlines([float("nan")], 1)


def test_fixed_budget_includes_equality_but_next_release_excludes_it() -> None:
    assert deadlines is timing.deadlines
    assert deadlines([10], 10)["late"] == 0
    assert timing.summarize([(0, 0, 0.01), (0.01, 0.01, 0.02)])["missed"] == 1
