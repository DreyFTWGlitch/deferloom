import time

import pytest

from deferloom.store import Store


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "t.db"))


def test_insert_and_get(store):
    t = store.insert("x", "[]", "{}", run_at=time.time() - 1)
    assert t.id == 1
    got = store.get(t.id)
    assert got.name == "x"
    assert got.state == "pending"


def test_claim_next_respects_run_at(store):
    store.insert("future", "[]", "{}", run_at=time.time() + 3600)
    t = store.insert("now", "[]", "{}", run_at=time.time() - 1)
    claimed = store.claim_next("default")
    assert claimed.id == t.id
    assert claimed.state == "running"


def test_mark_done_and_failed(store):
    t = store.insert("x", "[]", "{}", run_at=time.time() - 1)
    store.mark_done(t.id, {"v": 1})
    assert store.get(t.id).state == "done"
    t2 = store.insert("y", "[]", "{}", run_at=time.time() - 1)
    store.mark_failed(t2.id, "boom")
    assert store.get(t2.id).error == "boom"


def test_mark_done_non_json_result(store):
    class Widget:
        def __repr__(self):
            return "<Widget>"

    t = store.insert("x", "[]", "{}", run_at=time.time() - 1)
    store.mark_done(t.id, Widget())
    got = store.get(t.id)
    assert got.state == "done"
    assert "<Widget>" in got.result
