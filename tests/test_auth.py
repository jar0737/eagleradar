"""Konten: Passwort-Hash, Prüfung der Registrierung, Login und Demo-Konten (FA-17).

Die Tests mit `tx` brauchen die Datenbank (docker compose up -d) und werden sonst übersprungen.
"""

import pytest

from eagleradar import auth
from eagleradar.auth import AuthError

GOOD = {
    "username": "neu.nutzerin",
    "name": "Neu Nutzerin",
    "password": "sicher-123",
    "repeat": "sicher-123",
    "role": "analyse",
    "org": None,
}


def test_password_is_hashed_with_own_salt():
    first, second = auth.hash_password("geheim123"), auth.hash_password("geheim123")
    assert first != second  # eigenes Salz pro Hash
    assert "geheim123" not in first
    assert first.startswith("scrypt$")


def test_password_check():
    stored = auth.hash_password("geheim123")
    assert auth.verify_password("geheim123", stored)
    assert not auth.verify_password("geheim124", stored)
    assert not auth.verify_password("geheim123", "kaputt")
    assert not auth.verify_password("geheim123", "bcrypt$1$2$3$aa$bb")


def test_valid_registration_passes():
    auth.validate_registration(**GOOD)
    auth.validate_registration(**{**GOOD, "role": "einsatz", "org": "THW"})


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"name": "  "}, "Namen"),
        ({"username": "ab"}, "Benutzername"),
        ({"username": "mit leerzeichen"}, "Benutzername"),
        ({"password": "kurz", "repeat": "kurz"}, "mindestens 8"),
        ({"repeat": "anders-123"}, "nicht gleich"),
        ({"role": None}, "Rolle"),
        ({"role": "einsatz", "org": None}, "Organisation"),
    ],
)
def test_invalid_registration_explains_why(change, message):
    with pytest.raises(AuthError, match=message):
        auth.validate_registration(**{**GOOD, **change})


def test_username_ignores_case_and_spaces():
    assert auth.normalize_username("  Mira.L ") == "mira.l"


def test_register_and_login(tx):
    user = auth.register(tx, **GOOD)
    assert user == {
        "username": "neu.nutzerin",
        "name": "Neu Nutzerin",
        "role": "analyse",
        "org": "",
    }
    assert auth.authenticate(tx, "Neu.Nutzerin", "sicher-123") == user
    assert auth.authenticate(tx, "neu.nutzerin", "falsch-123") is None
    assert auth.authenticate(tx, "gibt.es.nicht", "sicher-123") is None


def test_password_is_not_stored_in_clear_text(tx):
    auth.register(tx, **GOOD)
    (stored,) = tx.execute(
        "SELECT password_hash FROM users WHERE username = 'neu.nutzerin'"
    ).fetchone()
    assert "sicher-123" not in stored


def test_einsatzkraft_keeps_org_analyst_does_not(tx):
    einsatz = auth.register(
        tx, **{**GOOD, "username": "tom.b", "role": "einsatz", "org": "Polizei"}
    )
    analyse = auth.register(tx, **{**GOOD, "org": "Polizei"})
    assert einsatz["org"] == "Polizei"
    assert analyse["org"] == ""


def test_username_taken(tx):
    auth.register(tx, **GOOD)
    with pytest.raises(AuthError, match="gibt es schon"):
        auth.register(tx, **{**GOOD, "username": "NEU.Nutzerin"})
    # die Verbindung ist danach weiter benutzbar
    assert auth.authenticate(tx, "neu.nutzerin", "sicher-123")


def test_demo_users_are_created_once(tx):
    auth.ensure_demo_users(tx)
    auth.ensure_demo_users(tx)
    rows = tx.execute(
        "SELECT username, role, org FROM users WHERE username IN ('einsatz', 'analyse')"
        " ORDER BY username"
    ).fetchall()
    assert rows == [("analyse", "analyse", None), ("einsatz", "einsatz", "Feuerwehr")]
    assert auth.authenticate(tx, "einsatz", auth.DEMO_PASSWORD)["name"] == "Tom Becker"


def test_database_rejects_unknown_role(tx):
    import psycopg

    tx.execute("SELECT 1")  # offene Transaktion: transaction() setzt dann nur einen Savepoint
    with pytest.raises(psycopg.errors.CheckViolation), tx.transaction():
        tx.execute(
            "INSERT INTO users (username, name, password_hash, role)"
            " VALUES ('x.y', 'X', 'h', 'admin')"
        )
