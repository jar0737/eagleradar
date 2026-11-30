"""Import posts from a JSONL file into PostgreSQL (FA-01). Works offline.

    uv run python -m eagleradar.ingest.import_posts                      # data/sample/posts.jsonl
    uv run python -m eagleradar.ingest.import_posts data/raw/posts.jsonl

One JSON object per line:
    id, text, timestamp (ISO 8601 with time zone), source        required
    author                                                        pseudonymized on import
    url, media_type ('text' or 'bild'), image_paths (list)        optional

A broken line is skipped and reported with its line number; the other lines are imported.
A post that is already in the database (same source and id) is not imported again.
"""

import argparse
import hashlib
import hmac
import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from eagleradar.db import connect

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_FILE = PROJECT_ROOT / "data" / "sample" / "posts.jsonl"

REQUIRED = ("id", "text", "timestamp", "source")
MEDIA_TYPES = ("text", "bild")  # keys of MARKER_SHAPES in ui/style.py (FA-08)
# Salts that everyone knows (.env.example) make pseudonyms reversible for real names.
PLACEHOLDER_SALTS = {"change-me", "BITTE_NOCH_NICHT_AENDERN"}


@dataclass(frozen=True)
class Skipped:
    line: int
    reason: str


@dataclass
class Report:
    read: int = 0
    imported: int = 0
    existing: int = 0
    skipped: list[Skipped] = field(default_factory=list)


def pseudonymize(author: str, secret: str) -> str:
    """Create a stable, non-reversible pseudonym for an author."""
    digest = hmac.new(secret.encode("utf-8"), author.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"user_{digest}"


def parse_post(line: str) -> dict:
    """One line of the file as a post. Raises ValueError with the reason if it is broken."""
    try:
        post = json.loads(line)
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON ({error.msg})") from None
    if not isinstance(post, dict):
        raise ValueError("not a JSON object")

    missing = [key for key in REQUIRED if post.get(key) in (None, "")]
    if missing:
        raise ValueError(f"missing {', '.join(missing)}")
    for key in ("text", "source", "timestamp"):
        if not isinstance(post[key], str):
            raise ValueError(f"{key} is not a string")
    if not isinstance(post["id"], str | int) or isinstance(post["id"], bool):
        raise ValueError("id is not a string or number")

    try:
        created_at = datetime.fromisoformat(post["timestamp"])
    except ValueError:
        raise ValueError(f"invalid timestamp {post['timestamp']!r}") from None
    if created_at.tzinfo is None:
        raise ValueError(f"timestamp {post['timestamp']!r} has no time zone")

    image_paths = post.get("image_paths") or []
    if not isinstance(image_paths, list) or not all(isinstance(p, str) for p in image_paths):
        raise ValueError("image_paths is not a list of strings")
    media_type = post.get("media_type") or ("bild" if image_paths else "text")
    if media_type not in MEDIA_TYPES:
        raise ValueError(f"media_type {media_type!r} is not one of {', '.join(MEDIA_TYPES)}")

    return {
        "id": str(post["id"]),
        "text": post["text"],
        "created_at": created_at,
        "source": post["source"],
        "author": post.get("author") or None,
        "url": post.get("url") or None,
        "media_type": media_type,
        "image_paths": image_paths,
    }


def read_posts(path: Path) -> tuple[list[dict], list[Skipped]]:
    """All valid posts of a JSONL file, and the lines that were skipped. Empty lines are ignored."""
    posts, skipped = [], []
    with path.open(encoding="utf-8") as file:
        for number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                posts.append(parse_post(line))
            except ValueError as error:
                skipped.append(Skipped(number, str(error)))
    return posts, skipped


def import_posts(conn: psycopg.Connection, posts: list[dict], secret: str) -> tuple[int, int]:
    """Insert posts and their image paths. Returns (imported, already there). The caller commits."""
    imported = 0
    with conn.cursor() as cursor:
        for post in posts:
            row = cursor.execute(
                "INSERT INTO posts (source, source_post_id, author_pseudonym, text, created_at,"
                " url, media_type) VALUES (%s, %s, %s, %s, %s, %s, %s)"
                " ON CONFLICT (source, source_post_id) DO NOTHING RETURNING id",
                (
                    post["source"],
                    post["id"],
                    pseudonymize(post["author"], secret) if post["author"] else None,
                    post["text"],
                    post["created_at"],
                    post["url"],
                    post["media_type"],
                ),
            ).fetchone()
            if row is None:
                continue
            imported += 1
            for path in post["image_paths"]:
                cursor.execute(
                    "INSERT INTO post_images (post_id, path) VALUES (%s, %s)", (row[0], path)
                )
    return imported, len(posts) - imported


def run(conn: psycopg.Connection, path: Path, secret: str) -> Report:
    posts, skipped = read_posts(path)
    imported, existing = import_posts(conn, posts, secret)
    return Report(len(posts) + len(skipped), imported, existing, skipped)


def salt() -> str:
    load_dotenv(PROJECT_ROOT / ".env")
    secret = os.getenv("PSEUDONYM_SALT", "").strip()
    if not secret or secret in PLACEHOLDER_SALTS:
        raise SystemExit(
            "Set PSEUDONYM_SALT in .env to a random string of your own, e.g. the output of:\n"
            '  uv run python -c "import secrets; print(secrets.token_hex(16))"'
        )
    return secret


def main() -> None:
    parser = argparse.ArgumentParser(description="Import posts from a JSONL file.")
    parser.add_argument("path", nargs="?", type=Path, default=DATA_FILE, help="JSONL file")
    args = parser.parse_args()
    secret = salt()

    try:
        with connect(connect_timeout=5) as conn:
            report = run(conn, args.path, secret)
    except FileNotFoundError:
        raise SystemExit(f"File not found: {args.path}") from None
    except (psycopg.errors.UndefinedTable, psycopg.errors.UndefinedColumn):
        raise SystemExit("The database schema is outdated. Run db/schema.sql first.") from None
    except psycopg.OperationalError as exc:
        raise SystemExit(f"Cannot reach the database (docker compose up -d): {exc}") from exc

    print(
        f"Read {report.read} posts from {args.path.name}: {report.imported} imported, "
        f"{report.existing} already in the database, {len(report.skipped)} skipped."
    )
    for item in report.skipped:
        print(f"  line {item.line}: {item.reason}")


if __name__ == "__main__":
    main()
