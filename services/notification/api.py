
import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title="FoodieHub Notification Service")

DATA = Path(os.getenv("DATA_DIR", "data"))
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "notifications.db"


def get_db():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    return db


def initialize_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event TEXT,
                order_id TEXT,
                user_id INTEGER,
                message TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                is_read INTEGER DEFAULT 0
            )
        """)

        # Add this column to existing databases if it is missing.
        columns = [
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(notifications)"
            ).fetchall()
        ]

        if "is_read" not in columns:
            db.execute(
                "ALTER TABLE notifications "
                "ADD COLUMN is_read INTEGER DEFAULT 0"
            )


initialize_db()


@app.get("/health")
def health():
    return {"service": "notification", "status": "ok"}


@app.get("/notifications/{user_id}")
def get_notifications(
    user_id: int,
    limit: int = Query(default=50, ge=1, le=100)
):
    with get_db() as db:
        rows = db.execute(
            """
            SELECT id, event, order_id, user_id,
                   message, created_at, is_read
            FROM notifications
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit)
        ).fetchall()

        unread = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM notifications
            WHERE user_id = ? AND is_read = 0
            """,
            (user_id,)
        ).fetchone()["total"]

    return {
        "notifications": [dict(row) for row in rows],
        "unread_count": unread
    }


@app.patch("/notifications/{user_id}/{notification_id}/read")
def mark_notification_read(user_id: int, notification_id: int):
    with get_db() as db:
        cursor = db.execute(
            """
            UPDATE notifications
            SET is_read = 1
            WHERE id = ? AND user_id = ?
            """,
            (notification_id, user_id)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Notification not found"
            )

    return {"message": "Notification marked as read"}


@app.patch("/notifications/{user_id}/read-all")
def mark_all_read(user_id: int):
    with get_db() as db:
        db.execute(
            """
            UPDATE notifications
            SET is_read = 1
            WHERE user_id = ? AND is_read = 0
            """,
            (user_id,)
        )

    return {"message": "All notifications marked as read"}
