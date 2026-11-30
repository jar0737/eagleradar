"""Shared fixtures.

Database tests are skipped when no database is running (start it with `docker compose up -d`).
In CI, EAGLERADAR_REQUIRE_DB=1 is set, so a missing database fails the build instead.
"""

import os

import psycopg
import pytest

from eagleradar.db import connect

REQUIRE_DB = os.getenv("EAGLERADAR_REQUIRE_DB") == "1"


@pytest.fixture(scope="module")
def conn():
    try:
        conn = connect(connect_timeout=5)
    except psycopg.OperationalError as exc:
        if REQUIRE_DB:
            pytest.fail(f"database required (EAGLERADAR_REQUIRE_DB=1) but not reachable: {exc}")
        pytest.skip("database not running (docker compose up -d)")
    yield conn
    conn.close()


@pytest.fixture
def tx(conn):
    """The connection, with everything a test writes rolled back afterwards."""
    yield conn
    conn.rollback()
