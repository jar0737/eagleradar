"""Daten für die Seiten der App, aus PostgreSQL."""

import pandas as pd
import psycopg

POST_COLUMNS = ["id", "source", "created_at", "event_type", "media_type", "text"]


def load_posts(conn: psycopg.Connection) -> pd.DataFrame:
    """Alle Beiträge, ältester zuerst. `created_at` mit Zeitzone, `event_type` None = ohne Typ."""
    rows = conn.execute(
        "SELECT id, source, created_at, event_type, media_type, text FROM posts"
        " ORDER BY created_at, id"
    ).fetchall()
    posts = pd.DataFrame(rows, columns=POST_COLUMNS)
    posts["created_at"] = pd.to_datetime(posts["created_at"], utc=True)
    posts["event_type"] = posts["event_type"].astype("object")
    return posts
