import pytest

from robotics_bench import deadlines


def test_deadlines() -> None:
    assert deadlines([1, None, 4, 3, 5], 3) == dict(total=5, late=3, longest=2)
    with pytest.raises(ValueError):
        deadlines([float("nan")], 1)
