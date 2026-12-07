"""Gate 2d: Full FastAPI REST Endpoint Integration Suite."""

from __future__ import annotations


def test_all_rest_endpoints_smoke(client):
    assert client.get("/healthz").status_code == 200

    ov = client.get("/api/overview")
    assert ov.status_code == 200
    ov_data = ov.json()
    assert len(ov_data["agents"]) == 33
    assert len(ov_data["demo_dataset"]["geo_signals"]) == 32
    assert ov_data["audit_chain_status"]["valid"] is True

    agents = client.get("/api/agents")
    assert agents.status_code == 200
    assert agents.json()["total_base_agents"] == 33
    assert len(agents.json()["ephemeral_subagents"]) == 13

    assert client.get("/api/connectors").status_code == 200

    # Trends scan (fast mode) + GET trends + detail
    scan = client.post(
        "/api/trends/scan",
        json={"query": "Chaqueta Geo 2026", "use_llm_enrichment": False},
    )
    assert scan.status_code == 200
    run_id = scan.json()["run_id"]
    assert client.get(f"/api/agent-runs/{run_id}").status_code == 200

    tr = client.get("/api/trends")
    assert tr.status_code == 200
    assert len(tr.json()["geo_signals_all_32"]) == 32
    assert client.get("/api/trends/trend_chaqueta_geo_2026").status_code == 200

    # Product sourcing + landed cost + what-if + dossier
    src = client.post(
        "/api/products/prod_chaqueta_geo_2026/source",
        json={"quantity": 300, "use_llm_deep_subagents": False},
    )
    assert src.status_code == 200
    assert len(src.json()["suppliers"]) >= 2

    lc = client.get("/api/products/prod_chaqueta_geo_2026/landed-cost")
    assert lc.status_code == 200
    assert lc.json()["delivery_estimate"]["under_30_days_eligible"] is True

    wi = client.post(
        "/api/products/prod_chaqueta_geo_2026/simulate-what-if",
        json={
            "supplier_id": "sup_vertex_shenzhen_demo",
            "logistics_mode": "maritimo_lcl",
            "quantity": 300,
            "fx_rate_usd_mxn": 21.0,
        },
    )
    assert wi.status_code == 200
    assert wi.json()["delivery_estimate"]["under_30_days_eligible"] is False
    assert wi.json()["delivery_estimate"]["confirmation_status"] == "por confirmar"

    dos = client.get("/api/products/prod_chaqueta_geo_2026/dossier")
    assert dos.status_code == 200
    assert "REQUEST FOR QUOTATION" in dos.json()["rfq_en"]

    # Stores connect + recommendations
    st = client.post(
        "/api/stores/connect",
        json={
            "platform": "shopify",
            "store_name": "Tienda Prueba MX",
            "store_domain": "prueba-mx.myshopify.com",
            "mode": "demo",
        },
    )
    assert st.status_code == 200
    store_id = st.json()["store"]["id"]

    rec = client.post(
        f"/api/stores/{store_id}/recommendations",
        json={"product_id": "prod_chaqueta_geo_2026", "suggested_price_mxn": 1190.0},
    )
    assert rec.status_code == 200
    assert rec.json()["store_product"]["requires_human_approval"] is True

    # Model evaluation
    ev = client.post("/api/models/evaluate", json={})
    assert ev.status_code == 200
    assert len(ev.json()["baselines"]) == 6

    # Audit ledger + SDD workspaces
    led = client.get("/api/audit-ledger")
    assert led.status_code == 200
    assert led.json()["chain_verification"]["valid"] is True

    ws = client.get("/api/sdd/workspaces")
    assert ws.status_code == 200
    assert len(ws.json()["presets"]) == 5


def test_cloud_cors_and_ephemeral_tmp_storage(monkeypatch):
    from fastapi.testclient import TestClient
    from app.config import get_settings, is_ephemeral_fs_env
    from app.db.database import DatabaseManager
    from app.main import create_app

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://paymex-custom.example.com")
    get_settings.cache_clear()
    try:
        assert is_ephemeral_fs_env() is True
        settings = get_settings()
        assert str(settings.db_path).startswith("/tmp")
        assert str(settings.workspace_dir).startswith("/tmp")
        assert "https://paymex-custom.example.com" in settings.allowed_origins

        tmp_db = DatabaseManager()
        assert str(tmp_db.db_path).startswith("/tmp")

        app = create_app()
        with TestClient(app) as c:
            res_vercel = c.options(
                "/api/overview",
                headers={
                    "Origin": "https://paymex-preview-123.vercel.app",
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert res_vercel.headers.get("access-control-allow-origin") == "https://paymex-preview-123.vercel.app"

            res_custom = c.options(
                "/api/overview",
                headers={
                    "Origin": "https://paymex-custom.example.com",
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert res_custom.headers.get("access-control-allow-origin") == "https://paymex-custom.example.com"
    finally:
        monkeypatch.delenv("VERCEL", raising=False)
        monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
        get_settings.cache_clear()

