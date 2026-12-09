"""Konten für Login und Registrierung (FA-17).

Ein Konto hat Benutzername, Name, Rolle ("einsatz" oder "analyse") und bei Einsatzkräften die
Organisation. Passwörter werden nie im Klartext gespeichert, nur als scrypt-Hash mit eigenem
Salz (hashlib, also keine zusätzliche Abhängigkeit). Die Tabelle steht in db/schema.sql.

Zwei Demo-Konten für die Präsentation legt die App beim ersten Aufruf der Login-Seite an:
    einsatz / demo1234   (Einsatzkraft, Feuerwehr)
    analyse / demo1234   (Analyst:in)
"""

import hashlib
import hmac
import re
import secrets

import psycopg

ROLE_KEYS = ("einsatz", "analyse")
ORGANISATIONS = ["Feuerwehr", "Polizei", "THW", "Rettungsdienst", "Katastrophenschutz", "Andere"]
MIN_PASSWORD = 8
USERNAME_RE = re.compile(r"[a-z0-9._-]{3,30}")

DEMO_PASSWORD = "demo1234"
DEMO_USERS = [
    {"username": "einsatz", "name": "Tom Becker", "role": "einsatz", "org": "Feuerwehr"},
    {"username": "analyse", "name": "Mira Lehmann", "role": "analyse", "org": None},
]

# scrypt-Parameter: etwa 50 ms pro Hash, 16 MB Speicher
_N, _R, _P = 2**14, 8, 1


class AuthError(ValueError):
    """Registrierung abgelehnt; die Nachricht ist für die Nutzer:in gedacht."""


def hash_password(password: str) -> str:
    """Hash im Format scrypt$n$r$p$salz$hash (alles, was zum Prüfen nötig ist)."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """True, wenn das Passwort zum gespeicherten Hash passt. Kaputte Hashes zählen als falsch."""
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        check = hashlib.scrypt(
            password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p)
        )
    except ValueError:
        return False
    return hmac.compare_digest(check.hex(), digest)


def normalize_username(username: str) -> str:
    """Benutzernamen sind nicht von Groß- und Kleinschreibung abhängig."""
    return username.strip().lower()


def validate_registration(
    username: str, name: str, password: str, repeat: str, role: str, org: str | None
) -> None:
    """Prüft die Eingaben der Registrierung; wirft AuthError mit einer verständlichen Meldung."""
    if not name.strip():
        raise AuthError("Bitte gib deinen Namen ein.")
    if not USERNAME_RE.fullmatch(normalize_username(username)):
        raise AuthError(
            "Der Benutzername braucht 3 bis 30 Zeichen: Buchstaben, Ziffern, Punkt, - oder _."
        )
    if len(password) < MIN_PASSWORD:
        raise AuthError(f"Das Passwort braucht mindestens {MIN_PASSWORD} Zeichen.")
    if password != repeat:
        raise AuthError("Die beiden Passwörter sind nicht gleich.")
    if role not in ROLE_KEYS:
        raise AuthError("Bitte wähle eine Rolle.")
    if role == "einsatz" and org not in ORGANISATIONS:
        raise AuthError("Bitte wähle deine Organisation.")


def _user(row) -> dict:
    username, name, role, org = row
    return {"username": username, "name": name, "role": role, "org": org or ""}


def register(
    conn: psycopg.Connection,
    username: str,
    name: str,
    password: str,
    repeat: str,
    role: str,
    org: str | None = None,
) -> dict:
    """Legt ein Konto an und gibt die Person zurück (wie nach dem Login)."""
    validate_registration(username, name, password, repeat, role, org)
    username = normalize_username(username)
    org = org if role == "einsatz" else None
    taken = "Diesen Benutzernamen gibt es schon. Bitte wähle einen anderen."
    if conn.execute("SELECT 1 FROM users WHERE username = %s", (username,)).fetchone():
        raise AuthError(taken)
    try:
        row = conn.execute(
            "INSERT INTO users (username, name, password_hash, role, org)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING username, name, role, org",
            (username, name.strip(), hash_password(password), role, org),
        ).fetchone()
    except psycopg.errors.UniqueViolation as exc:  # zwei Anmeldungen im selben Moment
        raise AuthError(taken) from exc
    return _user(row)


def authenticate(conn: psycopg.Connection, username: str, password: str) -> dict | None:
    """Die Person zum Benutzernamen, wenn das Passwort stimmt, sonst None."""
    row = conn.execute(
        "SELECT username, name, role, org, password_hash FROM users WHERE username = %s",
        (normalize_username(username),),
    ).fetchone()
    if row is None or not verify_password(password, row[4]):
        return None
    return _user(row[:4])


def ensure_demo_users(conn: psycopg.Connection) -> None:
    """Legt die Demo-Konten an, falls sie fehlen. Vorhandene Konten bleiben unverändert."""
    names = [u["username"] for u in DEMO_USERS]
    existing = {
        u for (u,) in conn.execute("SELECT username FROM users WHERE username = ANY(%s)", (names,))
    }
    for user in DEMO_USERS:
        if user["username"] in existing:
            continue
        conn.execute(
            "INSERT INTO users (username, name, password_hash, role, org)"
            " VALUES (%(username)s, %(name)s, %(hash)s, %(role)s, %(org)s)"
            " ON CONFLICT (username) DO NOTHING",
            {**user, "hash": hash_password(DEMO_PASSWORD)},
        )
