import pytest

from deferloom.cli import main


def test_prune_rejects_negative_days(tmp_path):
    db = str(tmp_path / "t.db")
    with pytest.raises(SystemExit) as exc:
        main(["prune", "--days", "-1", "--db", db])
    assert exc.value.code == 2


def test_prune_zero_days_ok(tmp_path, capsys):
    db = str(tmp_path / "t.db")
    assert main(["prune", "--days", "0", "--db", db]) == 0
    assert "pruned 0 tasks" in capsys.readouterr().out


def test_status_reports_counts(tmp_path, capsys):
    import time
    from deferloom.store import Store
    db = str(tmp_path / "t.db")
    store = Store(db)
    store.insert("a", "[]", "{}", run_at=time.time() - 1)
    t2 = store.insert("b", "[]", "{}", run_at=time.time() - 1)
    store.mark_done(t2.id, 1)
    assert main(["status", "--db", db]) == 0
    out = capsys.readouterr().out
    assert "pending: 1" in out
    assert "done: 1" in out


def test_prune_deletes_old_done_tasks(tmp_path, capsys):
    import time
    from deferloom.store import Store
    db = str(tmp_path / "t.db")
    store = Store(db)
    old = time.time() - 10 * 86400
    task = store.insert("old-done", "[]", "{}", run_at=old)
    store.mark_done(task.id, 1)
    # backdate updated_at so the cutoff actually catches it
    with store._write_lock:
        store._conn.execute("UPDATE tasks SET updated_at=?", (old,))
        store._conn.commit()
    assert main(["prune", "--days", "7", "--db", db]) == 0
    assert "pruned 1 tasks" in capsys.readouterr().out
    assert store.get(task.id) is None
