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
    "place",  # Ortsangabe des Markers, wie im Beitrag geschrieben
    "lat",
    "lon",
]


def load_posts(conn: psycopg.Connection) -> pd.DataFrame:
    """Alle Beiträge, ältester zuerst. `created_at` mit Zeitzone, `event_type` None = ohne Typ."""
    rows = conn.execute(
        "SELECT p.id, p.source, p.created_at, p.event_type, p.media_type, p.text,"
        " p.author_pseudonym, coalesce(w.reason, 'placed'), loc.mention_text, loc.lat, loc.lon"
        " FROM posts p"
        " LEFT JOIN posts_without_place w ON w.post_id = p.id"
        # Ein Punkt pro Beitrag, der genaueste: Kreuzung, dann Straße, Bahnhof oder Gebäude,
        # erst dann Ortsteil oder Bezirk. Sonst der zuerst genannte Ort, nicht die Konfidenz:
        # die ist für Ortsteile höher und sagt nichts darüber, wie genau der Punkt ist.
        " LEFT JOIN LATERAL ("
        "   SELECT m.mention_text, ST_Y(m.geom) AS lat, ST_X(m.geom) AS lon"
        "   FROM place_mentions m WHERE m.post_id = p.id AND m.geom IS NOT NULL"
        "   ORDER BY (m.geocoded_by = 'intersection') DESC,"
        "     EXISTS (SELECT 1 FROM places a WHERE a.kind IN ('locality', 'district')"
        "             AND ST_Equals(a.geom, m.geom)),"
        "     m.id"
        "   LIMIT 1"
        " ) loc ON true"
        " ORDER BY p.created_at, p.id"
    ).fetchall()
    posts = pd.DataFrame(rows, columns=POST_COLUMNS)
    posts["created_at"] = pd.to_datetime(posts["created_at"], utc=True)
    types = posts["event_type"].astype("object")
    posts["event_type"] = types.where(types.notna(), None)  # NaN -> None
    return posts
