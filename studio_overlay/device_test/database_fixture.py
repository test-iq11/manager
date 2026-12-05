"""Provision synthetic school data and verify results returned by Android SQLite."""
import argparse
import base64
import gzip
import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys=ON;
PRAGMA user_version=3;
CREATE TABLE pupils(id INTEGER PRIMARY KEY, name TEXT NOT NULL, notes TEXT);
CREATE TABLE attachments(id INTEGER PRIMARY KEY, pupil INTEGER NOT NULL REFERENCES pupils(id), body BLOB);
CREATE TABLE settings(id INTEGER PRIMARY KEY, enabled INTEGER NOT NULL);
INSERT INTO pupils VALUES(41,'تلميذ تجريبي',NULL),(93,'اسم مكرر',''),(102,'اسم مكرر','ملاحظة');
INSERT INTO attachments VALUES(71,41,X'0001FFAB'),(79,102,X'');
INSERT INTO settings VALUES(4,0),(12,1);
"""


def prepare(project):
    folder = project / 'integration_test'
    folder.mkdir(exist_ok=True)
    work = project / 'build/migration-device'
    work.mkdir(parents=True, exist_ok=True)
    source = work / 'original.sqlite'
    if source.exists():
        raise FileExistsError(source)
    with sqlite3.connect(source) as db:
        db.executescript(SCHEMA)
    encoded = base64.b64encode(gzip.compress(source.read_bytes(), mtime=0)).decode()
    (folder / 'migration_fixture.dart').write_text(f"const fixtureGzip = '{encoded}';\n")


def verify(project):
    folder = project / 'build/migration-device'
    with sqlite3.connect(f'file:{folder}/original.sqlite?mode=ro', uri=True) as old, \
            sqlite3.connect(f'file:{folder}/migrated.sqlite?mode=ro', uri=True) as new:
        assert old.execute('PRAGMA user_version').fetchone() == (3,)
        assert new.execute('PRAGMA user_version').fetchone() == (4,)
        assert new.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
        assert new.execute('PRAGMA foreign_key_check').fetchall() == []
        for table, before, after in [('pupils','name','full_name'),('attachments','body','body'),('settings','enabled','enabled')]:
            def records(db, column):
                extra = {'pupils':',notes','attachments':',pupil','settings':''}[table]
                return db.execute(f'SELECT id,{column}{extra} FROM {table} ORDER BY id').fetchall()
            assert records(old,before) == records(new,after), table
        rel = new.execute('PRAGMA foreign_key_list(attachments)').fetchone()
        assert rel[2:5] == ('pupils','pupil','id')
        assert new.execute('SELECT school_year FROM pupils').fetchall() == [(None,)] * 3
        assert new.execute('PRAGMA foreign_key_list(awards)').fetchone()[2:5] == ('pupils','parent_id','id')
        assert new.execute('SELECT count(*) FROM awards').fetchone() == (0,)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['prepare', 'verify'])
    parser.add_argument('project', type=Path)
    args = parser.parse_args()
    (prepare if args.command == 'prepare' else verify)(args.project.resolve())
