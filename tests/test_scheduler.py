from deferloom.scheduler import Scheduler, _poll_interval_from_env


def test_poll_interval_default(monkeypatch):
    monkeypatch.delenv("DEFERLOOM_POLL", raising=False)
    assert _poll_interval_from_env() == 0.25


def test_poll_interval_from_env(monkeypatch):
    monkeypatch.setenv("DEFERLOOM_POLL", "1.5")
    assert _poll_interval_from_env() == 1.5
    assert Scheduler().poll_interval == 1.5


def test_poll_interval_invalid_falls_back(monkeypatch):
    monkeypatch.setenv("DEFERLOOM_POLL", "fast")
    assert _poll_interval_from_env() == 0.25
    monkeypatch.setenv("DEFERLOOM_POLL", "-3")
    assert _poll_interval_from_env() == 0.25


def test_explicit_interval_wins(monkeypatch):
    monkeypatch.setenv("DEFERLOOM_POLL", "2")
    assert Scheduler(poll_interval=0.05).poll_interval == 0.05
