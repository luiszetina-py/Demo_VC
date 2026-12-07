"""Pytest fixtures providing isolated test SQLite database while preserving .env Groq config."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.db.database as db_mod
from app.db.database import DatabaseManager
from app.main import app


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    test_db = DatabaseManager(db_path=tmp_path / "test_paymex.db")
    monkeypatch.setattr(db_mod, "_db_instance", test_db)
    # Also patch get_db imported directly in modules
    import app.api.routes as routes_mod
    import app.engines.sdd_compiler as sdd_mod
    import app.security.audit_ledger as ledger_mod
    import app.agents.graph_orchestrator as graph_mod

    monkeypatch.setattr(routes_mod, "get_db", lambda: test_db)
    monkeypatch.setattr(sdd_mod, "get_db", lambda: test_db)
    monkeypatch.setattr(ledger_mod, "get_db", lambda: test_db)
    monkeypatch.setattr(graph_mod, "get_db", lambda: test_db)
    monkeypatch.setattr(graph_mod, "_CHECKPOINTER", None)
    monkeypatch.setattr(graph_mod, "_AIOSQLITE_CONN", None)
    monkeypatch.setattr(graph_mod, "_CHECKPOINTER_LOOP_ID", None)
    return test_db


@pytest.fixture()
def client(isolated_db):
    with TestClient(app) as tc:
        yield tc
