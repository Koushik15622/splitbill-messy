import sqlite3
from contextlib import closing

from app.config import database_path
from app.currency_utils import parse_paise


def _initialize(conn: sqlite3.Connection) -> None:
    # Existing databases keep their tables and gain the same lookup indexes.
    conn.executescript("""
        BEGIN;
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS members (
            group_id INTEGER NOT NULL REFERENCES groups(id),
            name TEXT NOT NULL,
            position INTEGER NOT NULL CHECK(position >= 0),
            UNIQUE(group_id, name)
        );
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL REFERENCES groups(id),
            payer TEXT NOT NULL,
            amount TEXT NOT NULL,
            description TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS expense_shares (
            expense_id INTEGER NOT NULL REFERENCES expenses(id),
            name TEXT NOT NULL,
            position INTEGER NOT NULL CHECK(position >= 0),
            UNIQUE(expense_id, name)
        );
        CREATE INDEX IF NOT EXISTS members_order ON members(group_id, position);
        CREATE INDEX IF NOT EXISTS expenses_order ON expenses(group_id, id);
        CREATE INDEX IF NOT EXISTS shares_order ON expense_shares(expense_id, position);
        PRAGMA user_version = 1;
        COMMIT;
    """)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(database_path())
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        if conn.execute("PRAGMA user_version").fetchone()[0] == 0:
            _initialize(conn)
        return conn
    except sqlite3.Error:
        conn.close()
        raise


def insert_group(name: str, participants: list[str]) -> int:
    with closing(get_conn()) as conn, conn:
        group_id = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,)).lastrowid
        conn.executemany(
            "INSERT INTO members (group_id, name, position) VALUES (?, ?, ?)",
            ((group_id, person, index) for index, person in enumerate(participants)),
        )
        return group_id


def get_group(group_id: int) -> dict | None:
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT id, name FROM groups WHERE id = ?", (str(group_id),)).fetchone()
        if row is None:
            return None
        members = conn.execute(
            "SELECT name FROM members WHERE group_id = ? ORDER BY position", (group_id,)
        )
        return {**row, "participants": [item["name"] for item in members]}


def insert_expense(group_id, payer, amount, description, participants):
    parse_paise(amount)
    with closing(get_conn()) as conn, conn:
        expense_id = conn.execute(
            "INSERT INTO expenses (group_id, payer, amount, description) VALUES (?, ?, ?, ?)",
            (group_id, payer, amount, description),
        ).lastrowid
        conn.executemany(
            "INSERT INTO expense_shares (expense_id, name, position) VALUES (?, ?, ?)",
            ((expense_id, person, index) for index, person in enumerate(participants)),
        )
        return expense_id


def list_expenses(group_id: int) -> list[dict]:
    with closing(get_conn()) as conn:
        rows = conn.execute(
            """
            SELECT e.id, e.payer, e.amount, e.description, s.name
            FROM expenses AS e
            LEFT JOIN expense_shares AS s ON s.expense_id = e.id
            WHERE e.group_id = ?
            ORDER BY e.id, s.position
        """,
            (group_id,),
        )
        expenses = {}
        for row in rows:
            if row["id"] not in expenses:
                expenses[row["id"]] = {
                    "id": row["id"],
                    "payer": row["payer"],
                    "amount": row["amount"],
                    "description": row["description"],
                    "participants": [],
                }
            if row["name"] is not None:
                expenses[row["id"]]["participants"].append(row["name"])
        return list(expenses.values())
