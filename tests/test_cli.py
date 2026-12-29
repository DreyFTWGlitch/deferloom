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
