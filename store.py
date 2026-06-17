"""SQLite persistence for parsed transaction receipts."""

from __future__ import annotations

import sqlite3
from collections import namedtuple
from pathlib import Path
from typing import Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS receipts (
    tx_hash      TEXT PRIMARY KEY,
    block_number INTEGER NOT NULL,
    status       INTEGER NOT NULL,
    gas_used     INTEGER NOT NULL,
    log_count    INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS receipts_status_idx ON receipts (status);
"""

ReceiptRow = namedtuple("ReceiptRow", "tx_hash block_number status gas_used log_count")

UPSERT = """
INSERT INTO receipts (tx_hash, block_number, status, gas_used, log_count)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(tx_hash) DO UPDATE SET
    block_number = excluded.block_number,
    status = excluded.status,
    gas_used = excluded.gas_used,
    log_count = excluded.log_count
"""


class ReceiptStore:
    """Thin wrapper around a sqlite connection that holds receipt rows."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection

    def __enter__(self) -> "ReceiptStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.close()
        return False

    def close(self) -> None:
        self._conn.close()

    def save(self, receipts: Iterable[object]) -> int:
        rows = [
            (item.tx_hash, item.block_number, item.status, item.gas_used, item.log_count)
            for item in receipts
        ]
        with self._conn:
            self._conn.executemany(UPSERT, rows)
        return len(rows)

    def count(self) -> int:
        (total,) = self._conn.execute("SELECT COUNT(*) FROM receipts").fetchone()
        return int(total)

    def failed(self) -> list[ReceiptRow]:
        cursor = self._conn.execute(
            "SELECT tx_hash, block_number, status, gas_used, log_count "
            "FROM receipts WHERE status = 0 ORDER BY block_number, tx_hash"
        )
        return [ReceiptRow(*row) for row in cursor]

    def total_gas(self) -> int:
        (total,) = self._conn.execute(
            "SELECT COALESCE(SUM(gas_used), 0) FROM receipts"
        ).fetchone()
        return int(total)


def open_store(path: Path) -> ReceiptStore:
    connection = sqlite3.connect(str(path))
    connection.executescript(SCHEMA)
    return ReceiptStore(connection)
