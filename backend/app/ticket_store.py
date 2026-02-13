"""变更工单存储（SQLite）"""
from __future__ import annotations

import json
import os
import sqlite3
from typing import Any

from app.change_ticket import next_state, utc_now_iso


BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DB_PATH = os.getenv("CHANGE_TICKET_DB", os.path.join(BASE_DIR, "data", "change_tickets.db"))


def _ensure_parent_dir() -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


def _connect() -> sqlite3.Connection:
    _ensure_parent_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_ticket_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS change_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scene TEXT NOT NULL,
                state TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                precheck_result_json TEXT NOT NULL DEFAULT '',
                postcheck_result_json TEXT NOT NULL DEFAULT '',
                precheck_evidence_json TEXT NOT NULL DEFAULT '',
                postcheck_evidence_json TEXT NOT NULL DEFAULT '',
                metadata_json TEXT NOT NULL DEFAULT '{}',
                last_action TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        _ensure_column(conn, "change_tickets", "precheck_evidence_json", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "change_tickets", "postcheck_evidence_json", "TEXT NOT NULL DEFAULT ''")
        conn.commit()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    existing = {row["name"] for row in rows}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _row_to_ticket(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "scene": row["scene"],
        "state": row["state"],
        "payload": json.loads(row["payload_json"]),
        "precheck_result": json.loads(row["precheck_result_json"]) if row["precheck_result_json"] else None,
        "postcheck_result": json.loads(row["postcheck_result_json"]) if row["postcheck_result_json"] else None,
        "precheck_evidence": json.loads(row["precheck_evidence_json"]) if row["precheck_evidence_json"] else None,
        "postcheck_evidence": json.loads(row["postcheck_evidence_json"]) if row["postcheck_evidence_json"] else None,
        "metadata": json.loads(row["metadata_json"]) if row["metadata_json"] else {},
        "last_action": row["last_action"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_ticket(scene: str, payload: dict[str, Any]) -> dict[str, Any]:
    now = utc_now_iso()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO change_tickets
            (scene, state, payload_json, created_at, updated_at)
            VALUES (?, 'draft', ?, ?, ?)
            """,
            (scene, json.dumps(payload, ensure_ascii=False), now, now),
        )
        ticket_id = cur.lastrowid
        conn.commit()
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise RuntimeError("创建工单后读取失败")
    return ticket


def get_ticket(ticket_id: int) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM change_tickets WHERE id = ?", (ticket_id,)).fetchone()
    if row is None:
        return None
    return _row_to_ticket(row)


def list_tickets(scene: str = "", state: str = "", limit: int = 50) -> list[dict[str, Any]]:
    sql = "SELECT * FROM change_tickets WHERE 1=1"
    params: list[Any] = []
    if scene:
        sql += " AND scene = ?"
        params.append(scene)
    if state:
        sql += " AND state = ?"
        params.append(state)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(max(1, min(limit, 500)))

    with _connect() as conn:
        rows = conn.execute(sql, tuple(params)).fetchall()
    return [_row_to_ticket(row) for row in rows]


def transition_ticket(ticket_id: int, action: str, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    meta = meta or {}
    with _connect() as conn:
        row = conn.execute("SELECT * FROM change_tickets WHERE id = ?", (ticket_id,)).fetchone()
        if row is None:
            raise KeyError(f"工单不存在: {ticket_id}")

        current_state = row["state"]
        target_state = next_state(current_state, action)
        now = utc_now_iso()

        metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
        metadata.update(meta)

        precheck_result_json = row["precheck_result_json"]
        postcheck_result_json = row["postcheck_result_json"]
        precheck_evidence_json = row["precheck_evidence_json"] if "precheck_evidence_json" in row.keys() else ""
        postcheck_evidence_json = row["postcheck_evidence_json"] if "postcheck_evidence_json" in row.keys() else ""
        if action == "pass_precheck" and "precheck_result" in meta:
            precheck_result_json = json.dumps(meta["precheck_result"], ensure_ascii=False)
        if action == "pass_precheck" and "precheck_evidence" in meta:
            precheck_evidence_json = json.dumps(meta["precheck_evidence"], ensure_ascii=False)
        if action in {"pass_postcheck", "require_rollback"} and "postcheck_result" in meta:
            postcheck_result_json = json.dumps(meta["postcheck_result"], ensure_ascii=False)
        if action in {"pass_postcheck", "require_rollback"} and "postcheck_evidence" in meta:
            postcheck_evidence_json = json.dumps(meta["postcheck_evidence"], ensure_ascii=False)

        conn.execute(
            """
            UPDATE change_tickets
            SET state = ?, precheck_result_json = ?, postcheck_result_json = ?,
                precheck_evidence_json = ?, postcheck_evidence_json = ?,
                metadata_json = ?, last_action = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                target_state,
                precheck_result_json,
                postcheck_result_json,
                precheck_evidence_json,
                postcheck_evidence_json,
                json.dumps(metadata, ensure_ascii=False),
                action,
                now,
                ticket_id,
            ),
        )
        conn.commit()

    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise RuntimeError("工单状态流转后读取失败")
    return ticket


def merge_ticket_metadata(ticket_id: int, meta_patch: dict[str, Any], last_action: str = "metadata_update") -> dict[str, Any]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM change_tickets WHERE id = ?", (ticket_id,)).fetchone()
        if row is None:
            raise KeyError(f"工单不存在: {ticket_id}")
        metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
        metadata.update(meta_patch)
        now = utc_now_iso()
        conn.execute(
            """
            UPDATE change_tickets
            SET metadata_json = ?, last_action = ?, updated_at = ?
            WHERE id = ?
            """,
            (json.dumps(metadata, ensure_ascii=False), last_action, now, ticket_id),
        )
        conn.commit()
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise RuntimeError("更新工单元数据后读取失败")
    return ticket
