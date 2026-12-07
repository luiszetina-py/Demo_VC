"""Complete Pay Mex REST + SSE Endpoints."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Request
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from app.agents.connectors import get_connectors_registry
from app.agents.deep_subagents import run_deep_sourcing_swarm
from app.agents.graph_orchestrator import (
    execute_swarm_run,
    resume_swarm_hitl,
    subscribe_run_events,
    unsubscribe_run_events,
)
from app.agents.llm_client import get_groq_manager
from app.agents.registry import (
    get_agent_catalog,
    get_agent_edges,
    get_ephemeral_subagent_templates,
)
from app.agents.tavily_gateway import get_tavily_gateway
from app.config import get_settings
from app.db.database import get_db
from app.db.seed_demo import DEMO_BANNER, build_demo_dataset
from app.engines.delivery_gate import evaluate_delivery_promise
from app.engines.forecasting import evaluate_challenger_vs_champion_and_baselines
from app.engines.optimizer import (
    compute_pareto_frontier,
    evaluate_buy_wait_negotiate,
    run_monte_carlo_landed_cost,
)
from app.engines.sdd_compiler import (
    apply_workspace_snapshot,
    compile_workspace_request,
    ensure_seed_workspaces,
    get_active_workspace_snapshot,
    get_default_fde_presets,
    list_workspace_snapshots,
    rollback_workspace_snapshot,
)
from app.engines.tax_landed_cost import calculate_landed_cost
from app.schemas.api import (
    ApprovalDecisionRequest,
    ConnectStoreRequest,
    CreateOfferRequest,
    LLMHealthResponse,
    ModelEvaluateRequest,
    SDDApplyRequest,
    SDDCompileRequest,
    SDDCompileResponse,
    SDDRollbackRequest,
    SourceProductRequest,
    StoreRecommendationsRequest,
    TrendScanRequest,
    WhatIfSimulationRequest,
)
from app.schemas.entities import (
    Approval,
    CommercialOffer,
    ConnectorStatus,
    EpistemicLabel,
    ProvenanceMeta,
    StoreConnection,
    StoreProduct,
)
from app.security.audit_ledger import (
    append_audit_event,
    list_audit_events,
    verify_ledger_chain,
)
from app.security.prompt_defense import sanitize_external_text, sanitize_html_xss, wrap_untrusted_for_llm

router = APIRouter(prefix="/api", tags=["PayMex"])


class _SDDIntentPatchSchema(BaseModel):
    name: str = Field(description="Nombre claro y profesional de la vista")
    persona_role: str = Field(description="Orquestador Maestro, CFO, Director de Compras, Comerciante, Analista o Consumidor")


def bootstrap_demo_persistence() -> None:
    """Seed persistent SQLite tables idempotently on startup."""
    db = get_db()
    ensure_seed_workspaces(db)
    demo = build_demo_dataset()

    # Seed approvals if empty
    if not db.fetch_all("SELECT id FROM approvals LIMIT 1"):
        for apr in demo["approvals"]:
            db.upsert_json(
                "approvals",
                "id",
                apr.id,
                {
                    "action_type": apr.action_type,
                    "entity_ref": apr.entity_ref,
                    "status": apr.status,
                    "created_at": apr.created_at.isoformat(),
                    "decided_at": apr.decided_at.isoformat() if apr.decided_at else None,
                },
                apr.model_dump(mode="json"),
            )

    # Seed store connections
    if not db.fetch_all("SELECT id FROM store_connections LIMIT 1"):
        for st in demo["stores"]:
            db.upsert_json(
                "store_connections",
                "id",
                st.id,
                {
                    "platform": st.platform,
                    "store_name": st.store_name,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
                st.model_dump(mode="json"),
            )
    if not db.fetch_all("SELECT id FROM store_products LIMIT 1"):
        for sp in demo["store_products"]:
            db.upsert_json(
                "store_products",
                "id",
                sp.id,
                {"store_id": sp.store_id, "product_id": sp.product_id, "status": sp.status},
                sp.model_dump(mode="json"),
            )

    # Seed offers
    if not db.fetch_all("SELECT id FROM commercial_offers LIMIT 1"):
        for off in demo["offers"]:
            db.upsert_json(
                "commercial_offers",
                "id",
                off.id,
                {
                    "product_id": off.product_id,
                    "status": off.status,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
                off.model_dump(mode="json"),
            )

    # Seed initial model evaluation
    if not db.fetch_all("SELECT id FROM model_evaluations LIMIT 1"):
        eval_res = evaluate_challenger_vs_champion_and_baselines()
        ev = eval_res["evaluation"]
        db.upsert_json(
            "model_evaluations",
            "id",
            ev.id,
            {"model_version_id": ev.model_version_id, "evaluated_at": ev.evaluated_at.isoformat()},
            eval_res,
        )

    # Seed initial audit event if empty
    if not db.fetch_all("SELECT id FROM audit_events LIMIT 1"):
        append_audit_event(
            actor="PayMex Bootstrap",
            event_type="system_initialized",
            payload_summary="Sistema inicializado con 10 invariantes duros, 33 agentes base y demo Chaqueta Geo 2026.",
            payload_json={"demo_mode": True, "model": get_settings().groq_model},
            db=db,
        )


@router.get("/health/llm", response_model=LLMHealthResponse)
async def get_llm_health() -> LLMHealthResponse:
    return await get_groq_manager().healthcheck()


@router.get("/health/connectors")
async def get_connectors_health() -> dict[str, Any]:
    """Verify real connectivity of Groq LLM + Tavily Search API + full connector registry."""
    groq_health, tavily_health = await asyncio.gather(
        get_groq_manager().healthcheck(),
        get_tavily_gateway().healthcheck(),
    )
    registry = get_connectors_registry()
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "groq": groq_health.model_dump(mode="json"),
        "tavily": tavily_health,
        "connectors": registry,
    }


@router.get("/overview")
async def get_overview() -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    demo = build_demo_dataset()
    approvals = [Approval.model_validate_json(r["payload_json"]) for r in db.fetch_all("SELECT payload_json FROM approvals ORDER BY created_at DESC")]
    stores = [StoreConnection.model_validate_json(r["payload_json"]) for r in db.fetch_all("SELECT payload_json FROM store_connections")]
    store_products = [StoreProduct.model_validate_json(r["payload_json"]) for r in db.fetch_all("SELECT payload_json FROM store_products")]
    offers = [CommercialOffer.model_validate_json(r["payload_json"]) for r in db.fetch_all("SELECT payload_json FROM commercial_offers ORDER BY created_at DESC")]
    runs = [json.loads(r["payload_json"]) for r in db.fetch_all("SELECT payload_json FROM agent_runs ORDER BY started_at DESC LIMIT 10")]
    eval_row = db.fetch_one("SELECT payload_json FROM model_evaluations ORDER BY evaluated_at DESC LIMIT 1")
    eval_data = json.loads(eval_row["payload_json"]) if eval_row else evaluate_challenger_vs_champion_and_baselines()
    active_ws = get_active_workspace_snapshot(db)
    tavily_gw = get_tavily_gateway()

    return {
        "platform": {
            "name": get_settings().app_name,
            "slogan": get_settings().slogan,
            "promise": get_settings().promise,
            "demo_banner": DEMO_BANNER,
            "llm_provider": "groq",
            "llm_model": get_settings().groq_model,
            "invariants": get_settings().invariants.model_dump(),
            "tavily": {
                "connector": "TAVILY_SEARCH_API",
                "status": tavily_gw.last_status if tavily_gw.last_status != "PENDIENTE" else "CONECTADA",
                "configured": bool(get_settings().tavily_api_key),
                "max_calls_per_run": get_settings().tavily_max_calls_per_run,
                "cache_ttl_seconds": get_settings().tavily_cache_ttl_seconds,
                "calls_total": tavily_gw.total_live_calls,
                "cache_hits": tavily_gw.total_cache_hits,
            },
        },
        "agents": get_agent_catalog(),
        "edges": get_agent_edges(),
        "ephemeral_subagent_templates": get_ephemeral_subagent_templates(),
        "connectors": get_connectors_registry(),
        "demo_dataset": demo,
        "approvals": [a.model_dump(mode="json") for a in approvals],
        "stores": [s.model_dump(mode="json") for s in stores],
        "store_products": [sp.model_dump(mode="json") for sp in store_products],
        "offers": [o.model_dump(mode="json") for o in offers],
        "recent_runs": runs,
        "model_governance": eval_data,
        "active_workspace": active_ws.model_dump(mode="json"),
        "audit_chain_status": verify_ledger_chain(db),
    }


@router.get("/agents")
async def list_agents() -> dict[str, Any]:
    return {
        "total_base_agents": 33,
        "agents": get_agent_catalog(),
        "edges": get_agent_edges(),
        "ephemeral_subagents": get_ephemeral_subagent_templates(),
    }


@router.get("/connectors")
async def list_connectors() -> dict[str, Any]:
    return {"connectors": get_connectors_registry()}


@router.post("/trends/scan")
async def scan_trends(req: TrendScanRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    safe_query = sanitize_external_text(req.query, "trend_scan_query")
    if safe_query.injection_detected:
        append_audit_event(
            actor="AG-31 Sentinel",
            event_type="prompt_injection_sanitized",
            payload_summary="Intento de inyección neutralizado en consulta de escaneo.",
            payload_json={"patterns": safe_query.matched_patterns},
        )
    run_rec = await execute_swarm_run(
        objective=(
            f"LIVE WEB INTELLIGENCE (Tavily + Groq 120B): {safe_query.sanitized_text}"
            if req.mode == "live"
            else f"Escaneo de demanda México + Sourcing Asia + Verificación para: {safe_query.sanitized_text}"
        ),
        product_id="prod_chaqueta_geo_2026" if req.mode == "demo" else f"live_{uuid.uuid4().hex[:8]}",
        quantity=req.quantity,
        use_llm=req.use_llm_enrichment,
        require_hitl=False,
        mode=req.mode,
        live_query=safe_query.sanitized_text,
    )
    return {
        "run_id": run_rec["id"],
        "mode": req.mode,
        "status": run_rec["status"],
        "epistemic_banner": (
            "LIVE WEB INTELLIGENCE (TAVILY + GROQ 120B) — HECHOS OBSERVADOS VS ESTIMACIONES"
            if req.mode == "live"
            else DEMO_BANNER
        ),
        "demo_banner": DEMO_BANNER,
        "run": run_rec,
    }


@router.get("/trends")
async def get_trends() -> dict[str, Any]:
    demo = build_demo_dataset()
    return {
        "demo_banner": DEMO_BANNER,
        "items": [
            {
                "id": "trend_chaqueta_geo_2026",
                "product": demo["product"].model_dump(mode="json"),
                "trend_score": demo["trend_score"].model_dump(mode="json"),
                "forecast": demo["forecast"].model_dump(mode="json"),
                "hypothesis": demo["hypothesis"].model_dump(mode="json"),
                "geo_signals_count": len(demo["geo_signals"]),
                "top_states": [s.model_dump(mode="json") for s in demo["geo_signals"][:6]],
                "comment_summary": demo["comment_summary"],
            }
        ],
        "geo_signals_all_32": [s.model_dump(mode="json") for s in demo["geo_signals"]],
        "creators": [c.model_dump(mode="json") for c in demo["creators"]],
        "posts": [p.model_dump(mode="json") for p in demo["posts"]],
    }


@router.get("/trends/{trend_id}")
async def get_trend_detail(trend_id: str) -> dict[str, Any]:
    demo = build_demo_dataset()
    if trend_id not in ("trend_chaqueta_geo_2026", "prod_chaqueta_geo_2026"):
        raise HTTPException(status_code=404, detail=f"Tendencia {trend_id} no encontrada.")
    return {
        "demo_banner": DEMO_BANNER,
        "trend_id": "trend_chaqueta_geo_2026",
        "product": demo["product"].model_dump(mode="json"),
        "variants": [v.model_dump(mode="json") for v in demo["variants"]],
        "entity_matches": [e.model_dump(mode="json") for e in demo["entity_matches"]],
        "trend_score": demo["trend_score"].model_dump(mode="json"),
        "forecast": demo["forecast"].model_dump(mode="json"),
        "hypothesis": demo["hypothesis"].model_dump(mode="json"),
        "thesis_evidence": [t.model_dump(mode="json") for t in demo["thesis_evidence"]],
        "geo_signals": [s.model_dump(mode="json") for s in demo["geo_signals"]],
        "creators": [c.model_dump(mode="json") for c in demo["creators"]],
        "comments": [c.model_dump(mode="json") for c in demo["comments"]],
        "comment_intents": [ci.model_dump(mode="json") for ci in demo["comment_intents"]],
        "comment_summary": demo["comment_summary"],
    }


@router.post("/products/{product_id}/source")
async def source_product(product_id: str, req: SourceProductRequest) -> dict[str, Any]:
    demo = build_demo_dataset()
    if product_id != demo["product"].id:
        raise HTTPException(status_code=404, detail=f"Producto {product_id} no encontrado.")
    deep_res = await run_deep_sourcing_swarm(
        product_id=product_id,
        quantity=req.quantity,
        supplier_id=req.supplier_ids[0] if req.supplier_ids else "sup_vertex_shenzhen_demo",
        logistics_mode="aereo_consol",
        use_llm=req.use_llm_deep_subagents,
    )
    append_audit_event(
        actor="AG-21/DeepAgents",
        event_type="product_sourcing_executed",
        payload_summary=f"Sourcing DeepAgents ejecutado para {product_id} ({req.quantity} u)",
        payload_json={"engine": deep_res["engine"], "status": deep_res["status"]},
    )
    return {
        "demo_banner": DEMO_BANNER,
        "product_id": product_id,
        "deep_agents_swarm": deep_res,
        "suppliers": [s.model_dump(mode="json") for s in demo["suppliers"]],
        "verifications": {k: v.model_dump(mode="json") for k, v in demo["verifications"].items()},
        "quotes": [q.model_dump(mode="json") for q in demo["quotes"]],
        "samples": [s.model_dump(mode="json") for s in demo["samples"]],
        "logistics_quotes": [l.model_dump(mode="json") for l in demo["logistics_quotes"]],
    }


@router.get("/products/{product_id}/landed-cost")
async def get_landed_cost(
    product_id: str,
    supplier_id: str = "sup_vertex_shenzhen_demo",
    logistics_mode: str = "aereo_consol",
    quantity: int = 300,
    fx_rate_usd_mxn: float = 19.85,
) -> dict[str, Any]:
    demo = build_demo_dataset()
    if product_id != demo["product"].id:
        raise HTTPException(status_code=404, detail=f"Producto {product_id} no encontrado.")
    quote = next((q for q in demo["quotes"] if q.supplier_id == supplier_id), demo["quotes"][0])
    logi = next(
        (l for l in demo["logistics_quotes"] if l.supplier_id == quote.supplier_id and l.mode == logistics_mode),
        demo["logistics_quotes"][0],
    )
    supplier = next((s for s in demo["suppliers"] if s.id == quote.supplier_id), demo["suppliers"][0])
    ver = demo["verifications"][supplier.id]
    lc = calculate_landed_cost(
        product=demo["product"],
        quote=quote,
        logistics=logi,
        quantity=quantity,
        fx_rate_usd_mxn=fx_rate_usd_mxn,
    )
    deliv = evaluate_delivery_promise(product_id, quote, logi)
    mc = run_monte_carlo_landed_cost(lc, deliv)
    policy = evaluate_buy_wait_negotiate(
        product=demo["product"],
        supplier=supplier,
        verification=ver,
        quote=quote,
        landed=lc,
        delivery=deliv,
        mc_summary=mc,
    )
    return {
        "demo_banner": DEMO_BANNER,
        "landed_cost": lc.model_dump(mode="json"),
        "delivery_estimate": deliv.model_dump(mode="json"),
        "monte_carlo": mc.model_dump(mode="json"),
        "policy": policy.model_dump(mode="json"),
    }


@router.post("/products/{product_id}/simulate-what-if")
async def simulate_what_if(product_id: str, req: WhatIfSimulationRequest) -> dict[str, Any]:
    demo = build_demo_dataset()
    if product_id != demo["product"].id:
        raise HTTPException(status_code=404, detail=f"Producto {product_id} no encontrado.")

    quote = next((q for q in demo["quotes"] if q.id == req.quote_id or q.supplier_id == req.supplier_id), demo["quotes"][0]).model_copy(deep=True)
    logi = next(
        (l for l in demo["logistics_quotes"] if l.supplier_id == quote.supplier_id and l.mode == req.logistics_mode),
        next((l for l in demo["logistics_quotes"] if l.mode == req.logistics_mode), demo["logistics_quotes"][0]),
    ).model_copy(deep=True)
    supplier = next((s for s in demo["suppliers"] if s.id == quote.supplier_id), demo["suppliers"][0])
    ver = demo["verifications"][supplier.id].model_copy(deep=True)

    # Apply interactive What-If overrides deterministically
    quote.inventory_confirmed = req.inventory_confirmed
    logi.is_confirmed_quote = req.logistics_quote_confirmed
    ver.kyc_status = "verificado" if req.kyc_verified else "pendiente"
    ver.beneficiary_change_flagged = req.beneficiary_changed_unverified
    if req.beneficiary_changed_unverified:
        ver.beneficiary_account_verified = False

    lc = calculate_landed_cost(
        product=demo["product"],
        quote=quote,
        logistics=logi,
        quantity=req.quantity,
        fx_rate_usd_mxn=req.fx_rate_usd_mxn,
        igi_rate_pct=req.igi_rate_pct,
        freight_multiplier=req.freight_multiplier,
        retail_price_override_mxn=req.retail_price_mxn,
    )
    deliv = evaluate_delivery_promise(product_id, quote, logi)
    mc = run_monte_carlo_landed_cost(lc, deliv, trials=req.monte_carlo_trials)
    policy = evaluate_buy_wait_negotiate(
        product=demo["product"],
        supplier=supplier,
        verification=ver,
        quote=quote,
        landed=lc,
        delivery=deliv,
        mc_summary=mc,
    )
    pareto = compute_pareto_frontier(
        product=demo["product"],
        suppliers=demo["suppliers"],
        verifications=demo["verifications"],
        quotes=demo["quotes"],
        logistics_quotes=demo["logistics_quotes"],
        quantities=[150, req.quantity, 600],
        fx_rate_usd_mxn=req.fx_rate_usd_mxn,
        igi_rate_pct=req.igi_rate_pct,
    )

    return {
        "demo_banner": DEMO_BANNER,
        "landed_cost": lc.model_dump(mode="json"),
        "delivery_estimate": deliv.model_dump(mode="json"),
        "monte_carlo": mc.model_dump(mode="json"),
        "policy": policy.model_dump(mode="json"),
        "pareto_frontier": [p.model_dump(mode="json") for p in pareto],
    }


@router.get("/products/{product_id}/dossier")
async def get_executive_dossier(product_id: str) -> dict[str, Any]:
    demo = build_demo_dataset()
    if product_id != demo["product"].id:
        raise HTTPException(status_code=404, detail=f"Producto {product_id} no encontrado.")
    lc = demo["landed_cost_air"]
    deliv = demo["delivery_air"]
    pol = demo["policy_air"]
    rfq_es = (
        f"SOLICITUD FORMAL DE COTIZACIÓN (RFQ) — PAY MEX\n"
        f"Producto: {demo['product'].name} (SKU {demo['product'].sku_root}) | HS Tentativo: {demo['product'].hs_code_tentative}\n"
        f"Cantidad objetivo: {lc.quantity} unidades (Tallas S/M/L · Colores Obsidian Navy / Arctic Slate)\n"
        f"Incoterm solicitado: FOB Shenzhen / Yantian (confirmar vigencia >= 15 días)\n"
        f"Requisitos obligatorios: Etiquetado NOM-004-SE-2021, muestra pre-embarque AQL, verificación KYC y cuenta bancaria corporativa.\n"
        f"Estado: BORRADOR SUJETO A APROBACIÓN HUMANA (HITL) · {DEMO_BANNER}"
    )
    rfq_en = (
        f"OFFICIAL REQUEST FOR QUOTATION (RFQ) — PAY MEX\n"
        f"Product: {demo['product'].name} (SKU {demo['product'].sku_root}) | Tentative HS: {demo['product'].hs_code_tentative}\n"
        f"Target Qty: {lc.quantity} pcs (Sizes S/M/L · Colors Obsidian Navy / Arctic Slate)\n"
        f"Requested Incoterm: FOB Shenzhen / Yantian (quote validity >= 15 days)\n"
        f"Mandatory Compliance: Mexico NOM-004-SE-2021 textile labeling, pre-shipment AQL sample, KYC & verified corporate beneficiary.\n"
        f"Status: DRAFT PENDING HUMAN APPROVAL (HITL) · {DEMO_BANNER}"
    )
    return {
        "demo_banner": DEMO_BANNER,
        "product": demo["product"].model_dump(mode="json"),
        "ten_point_validation": demo["product"].ten_point_validation,
        "trend_score": demo["trend_score"].model_dump(mode="json"),
        "hypothesis": demo["hypothesis"].model_dump(mode="json"),
        "landed_cost": lc.model_dump(mode="json"),
        "delivery_estimate": deliv.model_dump(mode="json"),
        "policy": pol.model_dump(mode="json"),
        "rfq_es": rfq_es,
        "rfq_en": rfq_en,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/offers")
async def create_offer(req: CreateOfferRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    demo = build_demo_dataset()
    quote = next((q for q in demo["quotes"] if q.supplier_id == req.supplier_id), demo["quotes"][0])
    logi = next(
        (l for l in demo["logistics_quotes"] if l.supplier_id == quote.supplier_id and l.mode == req.logistics_mode),
        demo["logistics_quotes"][0],
    )
    supplier = next((s for s in demo["suppliers"] if s.id == quote.supplier_id), demo["suppliers"][0])
    ver = demo["verifications"][supplier.id]
    lc = calculate_landed_cost(demo["product"], quote, logi, req.quantity, retail_price_override_mxn=req.unit_offer_price_mxn)
    deliv = evaluate_delivery_promise(req.product_id, quote, logi)
    pol = evaluate_buy_wait_negotiate(demo["product"], supplier, ver, quote, lc, deliv)

    # Trigger a real LangGraph run paused at HITL interrupt()!
    run_rec = await execute_swarm_run(
        objective=f"Preparar oferta {req.target_audience} ({req.quantity} u) para {req.product_id}",
        product_id=req.product_id,
        quantity=req.quantity,
        supplier_id=supplier.id,
        logistics_mode=logi.mode,
        use_llm=False,
        require_hitl=True,
    )

    off_id = f"off_{uuid.uuid4().hex[:8]}"
    offer = CommercialOffer(
        id=off_id,
        product_id=req.product_id,
        target_audience=req.target_audience,
        quantity=req.quantity,
        unit_price_mxn=req.unit_offer_price_mxn,
        total_price_mxn=round(req.unit_offer_price_mxn * req.quantity, 2),
        delivery_estimate=deliv,
        policy_action=pol.action,
        status="esperando_aprobacion_hitl",
        requires_human_approval=True,
        disclaimer=f"{DEMO_BANNER} · Oferta en borrador; sujeta a aprobación HITL. Pagos regulados (0 cripto).",
        provenance=ProvenanceMeta(
            epistemic_label=EpistemicLabel.SIMULACION_DEMO,
            source_name="AG-30 Commercial Offer & Checkout",
            observed_at=datetime.now(timezone.utc),
            confidence=0.88,
            is_demo=True,
        ),
    )
    db.upsert_json(
        "commercial_offers",
        "id",
        offer.id,
        {"product_id": offer.product_id, "status": offer.status, "created_at": datetime.now(timezone.utc).isoformat()},
        offer.model_dump(mode="json"),
    )

    apr_id = f"apr_{uuid.uuid4().hex[:8]}"
    apr = Approval(
        id=apr_id,
        action_type="authorize_purchase",
        entity_ref=offer.id,
        title=f"Autorizar Oferta {req.target_audience.upper()} · {req.quantity} u ({pol.action.value})",
        summary=f"Total ${offer.total_price_mxn:,.2f} MXN · {deliv.promise_text}",
        risk_level="medio",
        status="pending",
        requested_by_agent="AG-30 / LangGraph HITL",
        langgraph_thread_id=run_rec["thread_id"],
        created_at=datetime.now(timezone.utc),
    )
    db.upsert_json(
        "approvals",
        "id",
        apr.id,
        {
            "action_type": apr.action_type,
            "entity_ref": apr.entity_ref,
            "status": apr.status,
            "created_at": apr.created_at.isoformat(),
            "decided_at": None,
        },
        apr.model_dump(mode="json"),
    )
    append_audit_event(
        actor="AG-30",
        event_type="offer_staged_waiting_hitl",
        payload_summary=f"Oferta {offer.id} creada en pausa HITL (thread {run_rec['thread_id']})",
        payload_json={"offer_id": offer.id, "approval_id": apr.id, "thread_id": run_rec["thread_id"]},
    )
    return {
        "offer": offer.model_dump(mode="json"),
        "approval": apr.model_dump(mode="json"),
        "langgraph_run_id": run_rec["id"],
        "langgraph_thread_id": run_rec["thread_id"],
    }


@router.get("/approvals")
async def list_approvals() -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    rows = db.fetch_all("SELECT payload_json FROM approvals ORDER BY created_at DESC")
    return {"approvals": [json.loads(r["payload_json"]) for r in rows]}


@router.post("/approvals/{approval_id}/decide")
async def decide_approval(approval_id: str, req: ApprovalDecisionRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    row = db.fetch_one("SELECT payload_json FROM approvals WHERE id = ?", (approval_id,))
    if not row:
        raise HTTPException(status_code=404, detail=f"Aprobación {approval_id} no encontrada.")
    apr = Approval.model_validate_json(row["payload_json"])
    if apr.status != "pending":
        raise HTTPException(status_code=409, detail=f"La aprobación ya fue decidida ({apr.status}).")

    apr.status = req.decision
    apr.decided_by_human = sanitize_html_xss(req.decided_by_human)
    apr.decision_note = sanitize_html_xss(req.decision_note)
    apr.decided_at = datetime.now(timezone.utc)

    db.upsert_json(
        "approvals",
        "id",
        apr.id,
        {
            "action_type": apr.action_type,
            "entity_ref": apr.entity_ref,
            "status": apr.status,
            "created_at": apr.created_at.isoformat(),
            "decided_at": apr.decided_at.isoformat(),
        },
        apr.model_dump(mode="json"),
    )

    resumed_graph: Optional[dict[str, Any]] = None
    if apr.langgraph_thread_id:
        resumed_graph = await resume_swarm_hitl(
            thread_id=apr.langgraph_thread_id,
            decision=req.decision,
            decided_by=apr.decided_by_human,
            note=apr.decision_note,
        )

    # Update related store_product or commercial_offer status
    sp_row = db.fetch_one("SELECT payload_json FROM store_products WHERE id = ?", (apr.entity_ref,))
    if sp_row:
        sp = StoreProduct.model_validate_json(sp_row["payload_json"])
        sp.status = "aprobado_demo" if req.decision == "approved" else "borrador"
        db.upsert_json(
            "store_products",
            "id",
            sp.id,
            {"store_id": sp.store_id, "product_id": sp.product_id, "status": sp.status},
            sp.model_dump(mode="json"),
        )

    off_row = db.fetch_one("SELECT payload_json FROM commercial_offers WHERE id = ?", (apr.entity_ref,))
    if off_row:
        off = CommercialOffer.model_validate_json(off_row["payload_json"])
        off.status = "aprobada" if req.decision == "approved" else "rechazada"
        db.upsert_json(
            "commercial_offers",
            "id",
            off.id,
            {"product_id": off.product_id, "status": off.status, "created_at": datetime.now(timezone.utc).isoformat()},
            off.model_dump(mode="json"),
        )

    audit_evt = append_audit_event(
        actor=f"HITL:{apr.decided_by_human}",
        event_type="hitl_decision_recorded",
        payload_summary=f"HITL {req.decision.upper()} en {apr.id} ({apr.action_type})",
        payload_json={
            "approval_id": apr.id,
            "decision": req.decision,
            "entity_ref": apr.entity_ref,
            "note": apr.decision_note,
        },
        db=db,
    )
    return {
        "approval": apr.model_dump(mode="json"),
        "audit_event": audit_evt.model_dump(mode="json"),
        "langgraph_resumed": resumed_graph,
    }


@router.get("/stores")
async def list_stores() -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    stores = [json.loads(r["payload_json"]) for r in db.fetch_all("SELECT payload_json FROM store_connections")]
    products = [json.loads(r["payload_json"]) for r in db.fetch_all("SELECT payload_json FROM store_products")]
    return {"stores": stores, "store_products": products}


@router.post("/stores/connect")
async def connect_store(req: ConnectStoreRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    st_id = f"store_{req.platform}_{uuid.uuid4().hex[:6]}"
    status = ConnectorStatus.DEMO if req.mode == "demo" else ConnectorStatus.PENDIENTE
    conn = StoreConnection(
        id=st_id,
        platform=req.platform,
        store_name=sanitize_html_xss(req.store_name),
        store_domain=sanitize_html_xss(req.store_domain),
        connector_status=status,
        oauth_scopes=["read_products", "write_draft_products"] if req.mode == "demo" else [],
        synced_products_count=0,
        is_demo=(req.mode == "demo"),
        provenance=ProvenanceMeta(
            epistemic_label=EpistemicLabel.SIMULACION_DEMO,
            source_name="AG-28 Store Integration Agent",
            observed_at=datetime.now(timezone.utc),
            confidence=0.95,
            is_demo=True,
        ),
    )
    db.upsert_json(
        "store_connections",
        "id",
        conn.id,
        {"platform": conn.platform, "store_name": conn.store_name, "created_at": datetime.now(timezone.utc).isoformat()},
        conn.model_dump(mode="json"),
    )
    append_audit_event(
        actor="AG-28",
        event_type="store_connected",
        payload_summary=f"Tienda {conn.store_name} ({conn.platform}) conectada en modo {status.value}",
        payload_json={"store_id": conn.id, "platform": conn.platform},
        db=db,
    )
    return {"store": conn.model_dump(mode="json")}


@router.post("/stores/{store_id}/recommendations")
async def push_store_recommendation(store_id: str, req: StoreRecommendationsRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    s_row = db.fetch_one("SELECT payload_json FROM store_connections WHERE id = ?", (store_id,))
    if not s_row:
        raise HTTPException(status_code=404, detail=f"Tienda {store_id} no encontrada.")
    store = StoreConnection.model_validate_json(s_row["payload_json"])
    demo = build_demo_dataset()

    sp_id = f"sp_{uuid.uuid4().hex[:8]}"
    apr_id = f"apr_store_{uuid.uuid4().hex[:6]}"
    sp = StoreProduct(
        id=sp_id,
        store_id=store_id,
        product_id=req.product_id,
        draft_title=f"{demo['product'].name} · {store.store_name}",
        draft_description_sanitized=(
            f"{DEMO_BANNER} · Borrador creado por AG-29 Catalog Agent. "
            f"Entrega estimada {demo['delivery_air'].total_days_min}–{demo['delivery_air'].total_days_max} días (sujeto a confirmación). "
            "Publicación bloqueada hasta aprobación humana explícita."
        ),
        suggested_price_mxn=req.suggested_price_mxn,
        status="pendiente_aprobacion_humana",
        requires_human_approval=True,
        approval_id=apr_id,
        provenance=ProvenanceMeta(
            epistemic_label=EpistemicLabel.SIMULACION_DEMO,
            source_name="AG-29 Catalog & Listing Agent",
            observed_at=datetime.now(timezone.utc),
            confidence=0.90,
            is_demo=True,
        ),
    )
    db.upsert_json(
        "store_products",
        "id",
        sp.id,
        {"store_id": sp.store_id, "product_id": sp.product_id, "status": sp.status},
        sp.model_dump(mode="json"),
    )

    apr = Approval(
        id=apr_id,
        action_type="publish_store_product",
        entity_ref=sp.id,
        title=f"Publicar '{sp.draft_title}' en {store.platform}",
        summary=f"Precio sugerido ${sp.suggested_price_mxn:,.2f} MXN · Requiere aprobación humana (Regla #7).",
        risk_level="bajo",
        status="pending",
        requested_by_agent="AG-28 / AG-29",
        created_at=datetime.now(timezone.utc),
    )
    db.upsert_json(
        "approvals",
        "id",
        apr.id,
        {
            "action_type": apr.action_type,
            "entity_ref": apr.entity_ref,
            "status": apr.status,
            "created_at": apr.created_at.isoformat(),
            "decided_at": None,
        },
        apr.model_dump(mode="json"),
    )
    append_audit_event(
        actor="AG-29",
        event_type="store_draft_staged_hitl",
        payload_summary=f"Borrador {sp.id} enviado a cola HITL para {store.store_name}",
        payload_json={"store_id": store_id, "store_product_id": sp.id, "approval_id": apr.id},
        db=db,
    )
    return {
        "store_product": sp.model_dump(mode="json"),
        "approval": apr.model_dump(mode="json"),
    }


@router.post("/models/evaluate")
async def evaluate_models(req: ModelEvaluateRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    res = evaluate_challenger_vs_champion_and_baselines(
        candidate_version_id=req.candidate_version_id,
        dataset_split=req.dataset_split,
    )
    ev = res["evaluation"]
    db.upsert_json(
        "model_evaluations",
        "id",
        ev.id,
        {"model_version_id": ev.model_version_id, "evaluated_at": ev.evaluated_at.isoformat()},
        res,
    )
    append_audit_event(
        actor="AG-32",
        event_type="model_challenger_evaluated",
        payload_summary=f"Evaluación Challenger vs Champion + 6 baselines (Efficiency={ev.transaction_efficiency_score})",
        payload_json={"evaluation_id": ev.id, "promote_requested": req.promote_if_better},
        db=db,
    )
    return res


@router.get("/agent-runs/{run_id}")
async def get_agent_run(run_id: str) -> dict[str, Any]:
    db = get_db()
    row = db.fetch_one("SELECT payload_json FROM agent_runs WHERE id = ?", (run_id,))
    if not row:
        raise HTTPException(status_code=404, detail=f"AgentRun {run_id} no encontrado.")
    return json.loads(row["payload_json"])


@router.get("/agent-runs/{run_id}/stream")
async def stream_agent_run(run_id: str, request: Request):
    """Real SSE stream of typed LangGraph + Deep Agents telemetry events."""
    q = subscribe_run_events(run_id)

    async def event_gen():
        try:
            # Flush initial queue items plus brief keepalive window
            idle_ticks = 0
            while True:
                if await request.is_disconnected():
                    break
                try:
                    evt = await asyncio.wait_for(q.get(), timeout=1.0)
                    idle_ticks = 0
                    yield {"event": evt["event_type"], "data": json.dumps(evt, default=str)}
                    if evt.get("event_type") == "node_status" and evt.get("agent_id") == "AG-00" and evt.get("status") == "completed":
                        break
                except asyncio.TimeoutError:
                    idle_ticks += 1
                    yield {"event": "heartbeat", "data": json.dumps({"run_id": run_id, "tick": idle_ticks})}
                    if idle_ticks >= 5:
                        break
        finally:
            unsubscribe_run_events(run_id, q)

    return EventSourceResponse(event_gen())


@router.get("/audit-ledger")
async def get_audit_ledger(limit: int = 80) -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    events = list_audit_events(limit=limit, db=db)
    return {
        "chain_verification": verify_ledger_chain(db),
        "events": [e.model_dump(mode="json") for e in events],
    }


@router.get("/sdd/workspaces")
async def list_sdd_workspaces() -> dict[str, Any]:
    bootstrap_demo_persistence()
    db = get_db()
    active = get_active_workspace_snapshot(db)
    snaps = list_workspace_snapshots(db=db)
    presets = get_default_fde_presets()
    return {
        "active_snapshot": active.model_dump(mode="json"),
        "snapshots": [s.model_dump(mode="json") for s in snaps],
        "presets": {k: v.model_dump(mode="json") for k, v in presets.items()},
    }


@router.post("/sdd/compile", response_model=SDDCompileResponse)
async def sdd_compile(req: SDDCompileRequest, request: Request) -> SDDCompileResponse:
    bootstrap_demo_persistence()
    db = get_db()
    raw_body: dict[str, Any] = {}
    try:
        raw_body = await request.json()
    except Exception:
        pass
    raw_override = raw_body.get("spec_override") if isinstance(raw_body, dict) else None

    llm_patch: Optional[dict[str, Any]] = None
    if req.use_llm and req.prompt and not req.spec_override:
        mgr = get_groq_manager()
        safe_p = sanitize_external_text(req.prompt, "sdd_prompt")
        if not safe_p.injection_detected:
            msgs = [
                SystemMessage(
                    content=(
                        "Eres SDD-L4 Workspace Compiler Subagent de Pay Mex. "
                        "Devuelve nombre profesional de vista y persona_role."
                    )
                ),
                HumanMessage(content=wrap_untrusted_for_llm(safe_p.sanitized_text, "sdd_prompt")),
            ]
            parsed, _ = await mgr.invoke_structured(_SDDIntentPatchSchema, msgs, temperature=0.0)
            if parsed is not None:
                llm_patch = parsed.model_dump()

    spec, report, snap = compile_workspace_request(
        workspace_id=req.workspace_id,
        prompt=req.prompt,
        spec_override=req.spec_override,
        raw_override_dict=raw_override,
        author=sanitize_html_xss(req.author),
        llm_compiled_patch=llm_patch,
        db=db,
    )
    return SDDCompileResponse(
        compiled_spec=spec,
        verification_report=report,
        candidate_snapshot=snap,
    )


@router.post("/sdd/workspaces/{workspace_id}/apply")
async def sdd_apply(workspace_id: str, req: SDDApplyRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    try:
        snap = apply_workspace_snapshot(
            workspace_id=workspace_id,
            snapshot_id=req.snapshot_id,
            author=sanitize_html_xss(req.author),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"active_snapshot": snap.model_dump(mode="json")}


@router.post("/sdd/workspaces/{workspace_id}/rollback")
async def sdd_rollback(workspace_id: str, req: SDDRollbackRequest) -> dict[str, Any]:
    bootstrap_demo_persistence()
    try:
        snap = rollback_workspace_snapshot(
            workspace_id=workspace_id,
            target_snapshot_id=req.target_snapshot_id,
            author=sanitize_html_xss(req.author),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"active_snapshot": snap.model_dump(mode="json")}
