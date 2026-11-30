"""Popup für einen Marker auf der Karte (FA-03)."""

import hashlib
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from html import escape
from typing import Any
from zoneinfo import ZoneInfo

from eagleradar.ui.style import COLORS, EVENT_TYPES

POPUP_WIDTH = 300
MAX_TEXT = 280

_BERLIN = ZoneInfo("Europe/Berlin")
_PSEUDONYM = re.compile(r"user_[0-9a-f]{8,}")


def format_time(moment: datetime) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)  # die DB liefert UTC
    return moment.astimezone(_BERLIN).strftime("%d.%m.%Y, %H:%M Uhr")


def short_pseudonym(pseudonym: str) -> str:
    # Alles, was nicht wie ein Hash vom Import aussieht, wird nie roh angezeigt
    if not _PSEUDONYM.fullmatch(pseudonym):
        pseudonym = "user_" + hashlib.sha256(pseudonym.encode()).hexdigest()
    return "Nutzer_" + pseudonym[5:9]


def _text(value: Any) -> str | None:
    # In DataFrame-Zeilen steht für "leer" oft NaN statt None
    return value if isinstance(value, str) and value else None


def popup_html(
    post: Mapping[str, Any], place: str | None = None, locality: str | None = None
) -> str:
    """post: Zeile aus posts (dict oder DataFrame-Zeile)."""
    event = EVENT_TYPES.get(_text(post["event_type"]) or "")
    label = event["label"] if event else "Ohne Typ"
    color = event["color"] if event else COLORS["muted"]

    text = post["text"]
    if len(text) > MAX_TEXT:
        text = text[:MAX_TEXT].rstrip() + "…"

    author = _text(post.get("author_pseudonym"))
    who = f"als {short_pseudonym(author)} (pseudonymisiert)" if author else "ohne Autor"

    muted = f'style="color: {COLORS["muted"]}"'
    parts = [
        f'<div style="font-family: sans-serif; font-size: 13px; color: {COLORS["text"]}">',
        f'<b style="color: {color}"><span aria-hidden="true">● </span>{escape(label)}</b>',
    ]
    if place:
        where = f"{place}, {locality}" if locality else place
        parts.append(f"<div {muted}>Ort: {escape(where)}</div>")
    parts += [
        f'<p style="margin: 6px 0">{escape(text)}</p>',
        f"<div {muted}>Quelle: {escape(post['source'].capitalize())}, {escape(who)}</div>",
        f"<div {muted}>Zeitpunkt: {format_time(post['created_at'])}</div>",
        "</div>",
    ]
    return "".join(parts)
