import sqlite3
from contextlib import closing

import pytest

from app import db
from app.config import database_path


def test_bulk_read_preserves_order_and_isolation(client, group, monkeypatch):
    group_id = int(group.split("/")[-1])
    other = db.insert_group("Other", ["X"])
    db.insert_expense(other, "X", "1.00", "Other", ["X"])
    for i in range(100):
        db.insert_expense(group_id, "Dev", "3.00", str(i), ["Rhea", "Dev"])
    queries = []
    connect = db.get_conn

    def trace():
        conn = connect()
        conn.set_trace_callback(queries.append)
        return conn

    monkeypatch.setattr(db, "get_conn", trace)
    response = client.get(group + "/settlement")
    assert response.json() == {"transfers": [{"from": "Rhea", "to": "Dev", "amount": "200.00"}]}
    assert len([sql for sql in queries if sql.strip().startswith("SELECT")]) == 3
    rows = db.list_expenses(group_id)
    assert [r["description"] for r in rows] == [str(i) for i in range(100)]
    assert all(row["participants"] == ["Rhea", "Dev"] for row in rows)


def test_legacy_database(client):
    with closing(sqlite3.connect(database_path())) as conn:
        conn.executescript("""
            CREATE TABLE groups (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT);
            CREATE TABLE members (group_id INTEGER, name TEXT, position INTEGER);
            CREATE TABLE expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, group_id INTEGER,
                                   payer TEXT, amount TEXT, description TEXT);
            CREATE TABLE expense_shares (expense_id INTEGER, name TEXT, position INTEGER);
            INSERT INTO groups VALUES (1, 'Dinner');
            INSERT INTO members VALUES (1, 'A', 0), (1, 'B', 1);
            INSERT INTO expenses VALUES (1, 1, 'A', '0.00', 'old');
            INSERT INTO expense_shares VALUES (1, 'B', 0);
        """)
    db.insert_expense(1, "A", "2.00", "new", ["B"])
    assert client.get("/groups/1/settlement").json() == {
        "transfers": [{"from": "B", "to": "A", "amount": "2.00"}]
    }
    assert len(db.list_expenses(1)) == 2
    with closing(db.get_conn()) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
        assert "shares_order" in {
            r["name"] for r in conn.execute("PRAGMA index_list(expense_shares)")
        }


def test_new_database_integrity(client):
    with pytest.raises(sqlite3.IntegrityError):
        db.insert_group("Duplicate", ["Dev", "Dev"])
    assert db.get_group(1) is None
    with pytest.raises(sqlite3.IntegrityError):
        db.insert_expense(999, "A", "1.00", "orphan", ["A"])


def test_corrupt_database_is_not_a_missing_group(client):
    with open(database_path(), "wb") as handle:
        handle.write(b"invalid database")
    with pytest.raises(sqlite3.DatabaseError):
        client.get("/groups/1")
