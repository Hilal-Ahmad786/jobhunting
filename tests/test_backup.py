import sqlite3
import zipfile

import pytest

from core.utils.backup import create_backup, inspect_backup, restore_backup


def make_data(tmp_path):
    d = tmp_path / "data"
    (d / "browser_profile").mkdir(parents=True)
    (d / "browser_profile" / "cookies").write_text("secret")
    (d / "extension_token.txt").write_text("tok")
    (d / "inbox_decisions.json").write_text('{"a": 1}')
    con = sqlite3.connect(d / "jobs.db")
    con.execute("create table t(x)")
    con.execute("insert into t values (42)")
    con.commit()
    con.close()
    return d


def test_backup_excludes_secrets_and_restores(tmp_path):
    d = make_data(tmp_path)
    z, count = create_backup(tmp_path / "b.zip", d)
    names = zipfile.ZipFile(z).namelist()
    assert "inbox_decisions.json" in names and "jobs.db" in names
    assert not any("cookies" in n or "token" in n for n in names)
    assert inspect_backup(z)["files"] == count == 2
    (d / "inbox_decisions.json").write_text("changed")
    con = sqlite3.connect(d / "jobs.db"); con.execute("delete from t"); con.commit(); con.close()
    assert restore_backup(z, d) == 2
    assert (d / "inbox_decisions.json").read_text() == '{"a": 1}'
    assert sqlite3.connect(d / "jobs.db").execute("select x from t").fetchone() == (42,)
    assert list((d / "backups").glob("pre_restore_*.zip"))          # safety copy was taken


def test_restore_rejects_path_escape_and_non_backups(tmp_path):
    d = make_data(tmp_path)
    evil = tmp_path / "evil.zip"
    with zipfile.ZipFile(evil, "w") as zf:
        zf.writestr("backup_manifest.json", "{}")
        zf.writestr("../escaped.txt", "x")
    with pytest.raises(ValueError):
        restore_backup(evil, d)
    assert not (tmp_path / "escaped.txt").exists()
    plain = tmp_path / "plain.zip"
    with zipfile.ZipFile(plain, "w") as zf:
        zf.writestr("a.txt", "x")
    with pytest.raises(ValueError):
        inspect_backup(plain)
