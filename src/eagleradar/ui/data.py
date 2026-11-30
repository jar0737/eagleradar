"""Daten für die Seiten der App, aus PostgreSQL."""

import pandas as pd
import psycopg

POST_COLUMNS = [
    "id",
    "source",
    "created_at",
    "event_type",
    "media_type",
    "text",
    "author_pseudonym",
    "place_status",  # "placed" oder der Grund aus posts_without_place (FA-12)
]


def load_posts(conn: psycopg.Connection) -> pd.DataFrame:
    """Alle Beiträge, ältester zuerst. `created_at` mit Zeitzone, `event_type` None = ohne Typ."""
    rows = conn.execute(
        "SELECT p.id, p.source, p.created_at, p.event_type, p.media_type, p.text,"
        " p.author_pseudonym, coalesce(w.reason, 'placed')"
        " FROM posts p LEFT JOIN posts_without_place w ON w.post_id = p.id"
        " ORDER BY p.created_at, p.id"
    ).fetchall()
    posts = pd.DataFrame(rows, columns=POST_COLUMNS)
    posts["created_at"] = pd.to_datetime(posts["created_at"], utc=True)
    posts["event_type"] = posts["event_type"].astype("object")
    return posts
