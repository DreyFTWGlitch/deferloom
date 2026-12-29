import time

import pytest

from deferloom.core import defer, get_spec, _REGISTRY
from deferloom.store import get_store


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("DEFERLOOM_DB", str(tmp_path / "test.db"))
    import deferloom.store as store_mod
    store_mod._store = None
    yield
    store_mod._store = None


def test_defer_registers_and_delays():
    @defer
    def add(a, b):
        return a + b

    assert get_spec("add").name == "add"
    task = add.delay(2, 3)
    assert task.state == "pending"
    store = get_store()
    assert store.count_state("pending") == 1


def test_inline_call_still_works():
    @defer
    def mul(a, b):
        return a * b

    assert mul(6, 7) == 42


def test_custom_name_and_queue():
    @defer(name="heavy", queue="bulk", retries=1)
    def job():
        return 1

    spec = get_spec("heavy")
    assert spec.queue == "bulk"
    assert spec.retries == 1


def test_delay_accepts_kwargs():
    @defer
    def greet(name, punctuation="."):
        return f"hi {name}{punctuation}"

    task = greet.delay("bob", punctuation="!")
    assert task.args == ("bob",)
    assert task.kwargs == {"punctuation": "!"}
    assert task.state == "pending"


def test_package_root_exports():
    from deferloom import Backoff, enqueue, get_store, retrying
    assert callable(retrying) and callable(enqueue) and callable(get_store)
    assert Backoff().base == 0.5
