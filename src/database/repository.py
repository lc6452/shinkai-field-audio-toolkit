"""DB queries for sessions + recordings."""

from __future__ import annotations

import sqlite3
from typing import Any


RowDict = dict[str, Any]


def _row_to_dict(row: sqlite3.Row | None) -> RowDict | None:
    if row is None:
        return None
    return dict(row)


class Repository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    # sessions

    def list_sessions(self) -> list[RowDict]:
        rows = self.conn.execute(
            "SELECT * FROM sessions ORDER BY date IS NULL, date DESC, name COLLATE NOCASE"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_session(self, session_id: int) -> RowDict | None:
        row = self.conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return _row_to_dict(row)

    def get_session_by_name(self, name: str) -> RowDict | None:
        row = self.conn.execute(
            "SELECT * FROM sessions WHERE name = ?", (name,)
        ).fetchone()
        return _row_to_dict(row)

    def insert_session(self, data: dict[str, Any]) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO sessions (name, date, region, location, description, weather, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("name"),
                data.get("date"),
                data.get("region"),
                data.get("location"),
                data.get("description"),
                data.get("weather"),
                data.get("notes"),
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def update_session(self, session_id: int, data: dict[str, Any]) -> None:
        self.conn.execute(
            """
            UPDATE sessions
            SET name = ?, date = ?, region = ?, location = ?,
                description = ?, weather = ?, notes = ?
            WHERE id = ?
            """,
            (
                data.get("name"),
                data.get("date"),
                data.get("region"),
                data.get("location"),
                data.get("description"),
                data.get("weather"),
                data.get("notes"),
                session_id,
            ),
        )
        self.conn.commit()

    def delete_session(self, session_id: int) -> None:
        # FK is ON DELETE SET NULL so recordings stick around
        self.conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        self.conn.commit()

    # recordings

    def insert_recording(self, data: dict[str, Any]) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO recordings (
                filename, original_path, file_hash, duration, sample_rate, channels,
                file_size, region, location, environment, recording_date, recording_time,
                tags, notes, session_id, date_imported
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["filename"],
                data["original_path"],
                data["file_hash"],
                data.get("duration"),
                data.get("sample_rate"),
                data.get("channels"),
                data.get("file_size"),
                data.get("region"),
                data.get("location"),
                data.get("environment"),
                data.get("recording_date"),
                data.get("recording_time"),
                data.get("tags") or "",
                data.get("notes") or "",
                data.get("session_id"),
                data["date_imported"],
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def update_recording(self, recording_id: int, data: dict[str, Any]) -> None:
        self.conn.execute(
            """
            UPDATE recordings
            SET region = ?, location = ?, environment = ?, recording_date = ?,
                recording_time = ?, tags = ?, notes = ?, session_id = ?
            WHERE id = ?
            """,
            (
                data.get("region"),
                data.get("location"),
                data.get("environment"),
                data.get("recording_date"),
                data.get("recording_time"),
                data.get("tags") or "",
                data.get("notes") or "",
                data.get("session_id"),
                recording_id,
            ),
        )
        self.conn.commit()

    def bulk_update_recordings(
        self,
        recording_ids: list[int],
        *,
        region: str | None = None,
        location: str | None = None,
        session_id: int | None | object = ...,
        tags: str | None = None,
        apply_region: bool = False,
        apply_location: bool = False,
        apply_session: bool = False,
        apply_tags: bool = False,
    ) -> None:
        if not recording_ids:
            return
        placeholders = ",".join("?" for _ in recording_ids)
        assignments: list[str] = []
        values: list[Any] = []
        if apply_region:
            assignments.append("region = ?")
            values.append(region)
        if apply_location:
            assignments.append("location = ?")
            values.append(location)
        if apply_session:
            assignments.append("session_id = ?")
            values.append(session_id)
        if apply_tags:
            assignments.append("tags = ?")
            values.append(tags or "")
        if not assignments:
            return
        sql = f"UPDATE recordings SET {', '.join(assignments)} WHERE id IN ({placeholders})"
        self.conn.execute(sql, [*values, *recording_ids])
        self.conn.commit()

    def delete_recording(self, recording_id: int) -> None:
        self.conn.execute("DELETE FROM recordings WHERE id = ?", (recording_id,))
        self.conn.commit()

    def get_recording(self, recording_id: int) -> RowDict | None:
        row = self.conn.execute(
            """
            SELECT r.*, s.name AS session_name
            FROM recordings r
            LEFT JOIN sessions s ON s.id = r.session_id
            WHERE r.id = ?
            """,
            (recording_id,),
        ).fetchone()
        return _row_to_dict(row)

    def find_by_hash(self, file_hash: str) -> list[RowDict]:
        rows = self.conn.execute(
            "SELECT * FROM recordings WHERE file_hash = ?", (file_hash,)
        ).fetchall()
        return [dict(r) for r in rows]

    def find_by_original_path(self, original_path: str) -> RowDict | None:
        row = self.conn.execute(
            "SELECT * FROM recordings WHERE original_path = ?", (original_path,)
        ).fetchone()
        return _row_to_dict(row)

    def list_recordings_for_session(self, session_id: int) -> list[RowDict]:
        rows = self.conn.execute(
            """
            SELECT r.*, s.name AS session_name
            FROM recordings r
            LEFT JOIN sessions s ON s.id = r.session_id
            WHERE r.session_id = ?
            ORDER BY r.filename COLLATE NOCASE
            """,
            (session_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def distinct_values(self, column: str) -> list[str]:
        allowed = {"region", "location", "environment"}
        if column not in allowed:
            raise ValueError(f"Unsupported column: {column}")
        rows = self.conn.execute(
            f"""
            SELECT DISTINCT {column} AS value
            FROM recordings
            WHERE {column} IS NOT NULL AND TRIM({column}) != ''
            ORDER BY value COLLATE NOCASE
            """
        ).fetchall()
        return [str(r["value"]) for r in rows]

    def search_recordings(
        self,
        *,
        query: str = "",
        region: str = "",
        location: str = "",
        environment: str = "",
        tags: str = "",
        session_id: int | None = None,
    ) -> list[RowDict]:
        clauses: list[str] = []
        params: list[Any] = []

        q = (query or "").strip()
        if q:
            like = f"%{q}%"
            clauses.append(
                """(
                    r.filename LIKE ? COLLATE NOCASE
                    OR IFNULL(r.tags, '') LIKE ? COLLATE NOCASE
                    OR IFNULL(r.environment, '') LIKE ? COLLATE NOCASE
                    OR IFNULL(r.notes, '') LIKE ? COLLATE NOCASE
                )"""
            )
            params.extend([like, like, like, like])

        if region.strip():
            clauses.append("IFNULL(r.region, '') = ? COLLATE NOCASE")
            params.append(region.strip())
        if location.strip():
            clauses.append("IFNULL(r.location, '') = ? COLLATE NOCASE")
            params.append(location.strip())
        if environment.strip():
            clauses.append("IFNULL(r.environment, '') = ? COLLATE NOCASE")
            params.append(environment.strip())
        if tags.strip():
            clauses.append("IFNULL(r.tags, '') LIKE ? COLLATE NOCASE")
            params.append(f"%{tags.strip()}%")
        if session_id is not None:
            clauses.append("r.session_id = ?")
            params.append(session_id)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT r.*, s.name AS session_name
            FROM recordings r
            LEFT JOIN sessions s ON s.id = r.session_id
            {where}
            ORDER BY r.filename COLLATE NOCASE
        """
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
