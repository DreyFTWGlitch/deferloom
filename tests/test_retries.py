import time

import pytest

from deferloom.retries import Backoff, retrying


def test_backoff_grows_and_caps():
    b = Backoff(base=1.0, factor=2.0, max_delay=10.0, jitter=0.0)
    assert b.delay_for(1) == 1.0
    assert b.delay_for(2) == 2.0
    assert b.delay_for(10) == 10.0


def test_retrying_succeeds_after_failures():
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("transient")
        return "ok"

    assert retrying(flaky, retries=5, backoff=Backoff(base=0.0, jitter=0.0))() == "ok"
    assert calls["n"] == 3


def test_retrying_gives_up():
    def always():
        raise RuntimeError("nope")

    with pytest.raises(RuntimeError):
        retrying(always, retries=2, backoff=Backoff(base=0.0, jitter=0.0))()


def test_retrying_zero_retries_runs_once():
    calls = {"n": 0}

    def boom():
        calls["n"] += 1
        raise RuntimeError("x")

    with pytest.raises(RuntimeError):
        retrying(boom, retries=0, backoff=Backoff(base=0.0, jitter=0.0))()
    assert calls["n"] == 1


def test_retrying_zero_retries_success():
    assert retrying(lambda: 7, retries=0)() == 7


def test_retrying_preserves_metadata():
    def sample(a, b=2):
        """Add two numbers."""
        return a + b

    wrapped = retrying(sample, retries=1, backoff=Backoff(base=0.0, jitter=0.0))
    assert wrapped.__name__ == "sample"
    assert wrapped.__doc__ == "Add two numbers."
