"""Import synthetic posts from JSONL into PostgreSQL."""

import hashlib
import hmac
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from eagleradar.db import connect


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_FILE = PROJECT_ROOT / "data" / "sample" / "posts.jsonl"


def pseudonymize(author: str, secret: str) -> str:
    """Create a stable, non-reversible pseudonym for an author."""
    digest = hmac.new(
        secret.encode("utf-8"),
        author.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"user_{digest}"


def load_posts(path: Path) -> list[dict]:
    """Read posts from a JSONL file."""
    posts = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                post = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {error}"
                ) from error

            posts.append(post)

    return posts


def import_posts() -> None:
    """Import posts, pseudonymizing authors and skipping duplicates."""
    load_dotenv(PROJECT_ROOT / ".env")

    secret = os.getenv("PSEUDONYM_SALT")
    if not secret or secret == "BITTE_NOCH_NICHT_AENDERN":
        raise RuntimeError("PSEUDONYM_SALT is missing in .env")

    posts = load_posts(DATA_FILE)

    inserted = 0

    with connect() as connection:
        with connection.cursor() as cursor:
            for post in posts:
                author = post.get("author")
                author_pseudonym = (
                    pseudonymize(author, secret) if author else None
                )

                cursor.execute(
                    """
                    INSERT INTO posts (
                        source,
                        source_post_id,
                        author_pseudonym,
                        text,
                        created_at,
                        url
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (source, source_post_id) DO NOTHING
                    """,
                    (
                        post["source"],
                        post["id"],
                        author_pseudonym,
                        post["text"],
                        post["timestamp"],
                        post.get("url"),
                    ),
                )

                if cursor.rowcount == 1:
                    inserted += 1

    print(f"Import finished: {inserted} new posts.")
    print(f"Read {len(posts)} posts from {DATA_FILE.name}.")


if __name__ == "__main__":
    import_posts()
