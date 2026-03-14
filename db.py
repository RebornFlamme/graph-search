import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / 'search.db'


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = _connect()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS user (
            user_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS query (
            query_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER,
            query     TEXT NOT NULL,
            parent_id INTEGER REFERENCES query(query_id),
            root_id   INTEGER
        );
        CREATE TABLE IF NOT EXISTS document (
            result_id INTEGER PRIMARY KEY AUTOINCREMENT,
            author    TEXT,
            text      TEXT,
            chunk     TEXT
        );
        CREATE TABLE IF NOT EXISTS query_results (
            query_id  INTEGER NOT NULL REFERENCES query(query_id),
            result_id INTEGER NOT NULL REFERENCES document(result_id),
            rank      INTEGER NOT NULL,
            PRIMARY KEY (query_id, result_id)
        );
    ''')
    conn.commit()
    conn.close()


def save_query(query_text: str, parent_id: int | None = None, root_id: int | None = None) -> int:
    conn = _connect()
    cur = conn.execute(
        'INSERT INTO query (query, parent_id, root_id) VALUES (?, ?, ?)',
        (query_text, parent_id, root_id),
    )
    conn.commit()
    query_id = cur.lastrowid or 0
    conn.close()
    return query_id


def save_results(query_id: int, docs) -> None:
    """Insert documents and link them to the query. Sets doc.id to the DB result_id."""
    conn = _connect()
    for rank, doc in enumerate(docs):
        cur = conn.execute(
            'INSERT INTO document (author, text, chunk) VALUES (?, ?, ?)',
            (doc.author, doc.text, doc.chunk),
        )
        result_id = cur.lastrowid
        doc.id = result_id
        conn.execute(
            'INSERT INTO query_results (query_id, result_id, rank) VALUES (?, ?, ?)',
            (query_id, result_id, rank),
        )
    conn.commit()
    conn.close()


def get_results(query_id: int) -> list[dict]:
    conn = _connect()
    rows = conn.execute('''
        SELECT d.result_id, d.author, d.text, d.chunk, qr.rank
        FROM query_results qr
        JOIN document d ON d.result_id = qr.result_id
        WHERE qr.query_id = ?
        ORDER BY qr.rank
    ''', (query_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_result(result_id: int) -> dict:
    conn = _connect()
    row = conn.execute('SELECT * FROM document WHERE result_id = ?', (result_id,)).fetchone()
    conn.close()
    return dict(row) if row else {}


def get_query(query_id: int) -> dict:
    conn = _connect()
    row = conn.execute('SELECT * FROM query WHERE query_id = ?', (query_id,)).fetchone()
    conn.close()
    return dict(row) if row else {}


def remove_result_from_query(query_id: int, result_id: int) -> None:
    conn = _connect()
    conn.execute(
        'DELETE FROM query_results WHERE query_id = ? AND result_id = ?',
        (query_id, result_id),
    )
    conn.commit()
    conn.close()


init_db()