"""Explicitly opened SQLite state store for canonical blocks and alerts."""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from monitoring.engine import Alert


class SQLiteStateStore:
    """Persist only monitoring metadata and alerts; never wallet secrets."""

    def __init__(self, path: str | Path) -> None:
        if not isinstance(path, (str, Path)):
            raise ValueError("A local SQLite path is required")
        path_text = str(path)
        if not path_text.strip() or path_text.startswith("file:"):
            raise ValueError("A local SQLite path is required; URI paths are disabled")
        self._connection = sqlite3.connect(
            path_text,
            check_same_thread=False,
            isolation_level=None,
        )
        self._connection.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS canonical_blocks (
                    network TEXT NOT NULL,
                    block_number INTEGER NOT NULL,
                    block_hash TEXT NOT NULL,
                    PRIMARY KEY (network, block_number)
                );
                CREATE TABLE IF NOT EXISTS monitoring_alerts (
                    event_id TEXT PRIMARY KEY,
                    network TEXT NOT NULL,
                    block_number INTEGER NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS monitoring_alerts_network_block
                    ON monitoring_alerts(network, block_number);
                """
            )

    def load_block_hashes(self, network: str) -> dict[int, str]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT block_number, block_hash FROM canonical_blocks "
                "WHERE network = ? ORDER BY block_number",
                (network,),
            ).fetchall()
            return {int(row["block_number"]): row["block_hash"] for row in rows}

    def load_alerts(self, network: str) -> tuple[Alert, ...]:
        from monitoring.engine import Alert

        with self._lock:
            rows = self._connection.execute(
                "SELECT payload FROM monitoring_alerts WHERE network = ? "
                "ORDER BY block_number, event_id",
                (network,),
            ).fetchall()
            return tuple(Alert(**json.loads(row["payload"])) for row in rows)

    def save_block(self, network: str, block_number: int, block_hash: str) -> None:
        with self._lock:
            self._connection.execute(
                "INSERT INTO canonical_blocks(network, block_number, block_hash) "
                "VALUES (?, ?, ?) ON CONFLICT(network, block_number) "
                "DO UPDATE SET block_hash = excluded.block_hash",
                (network, block_number, block_hash),
            )

    def save_alert(self, alert: Alert) -> None:
        payload = json.dumps(
            {
                "event_id": alert.event_id,
                "event_type": alert.event_type,
                "network": alert.network,
                "block_number": alert.block_number,
                "block_hash": alert.block_hash,
                "transaction_hash": alert.transaction_hash,
                "log_index": alert.log_index,
                "severity": alert.severity,
                "details": dict(alert.details),
                "finality_status": alert.finality_status,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        with self._lock:
            self._connection.execute(
                "INSERT INTO monitoring_alerts(event_id, network, block_number, payload) "
                "VALUES (?, ?, ?, ?) ON CONFLICT(event_id) "
                "DO UPDATE SET payload = excluded.payload",
                (alert.event_id, alert.network, alert.block_number, payload),
            )

    def rollback(self, network: str, block_number: int) -> None:
        """Atomically delete alerts and block hashes on an orphaned branch."""
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                self._connection.execute(
                    "DELETE FROM monitoring_alerts "
                    "WHERE network = ? AND block_number >= ?",
                    (network, block_number),
                )
                self._connection.execute(
                    "DELETE FROM canonical_blocks "
                    "WHERE network = ? AND block_number >= ?",
                    (network, block_number),
                )
                self._connection.execute("COMMIT")
            except Exception:
                self._connection.execute("ROLLBACK")
                raise

    def close(self) -> None:
        with self._lock:
            self._connection.close()
