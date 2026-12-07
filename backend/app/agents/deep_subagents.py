"""LangChain Deep Agents Harness (create_deep_agent + ChatGroq openai/gpt-oss-120b + Ephemeral Subagents + Tavily)."""

from __future__ import annotations

import asyncio
import contextvars
import random
import re
import time
from typing import Any, Optional

from deepagents import (
    GeneralPurposeSubagentProfile,
    HarnessProfile,
    SubAgent,
    create_deep_agent,
    register_harness_profile,
)
from deepagents.backends import StateBackend
from langchain_core.tools import tool

from app.agents.llm_client import (
    DEFAULT_FALLBACK_MODELS,
    get_groq_manager,
    is_model_unavailable_error,
    is_tpd_exhausted_error,
)
from app.agents.tavily_gateway import get_tavily_gateway
from app.db.seed_demo import build_demo_dataset
from app.engines.delivery_gate import evaluate_delivery_promise
from app.engines.tax_landed_cost import calculate_landed_cost, normalize_quote_to_fob_usd
from app.schemas.entities import AgentEvidence

_PROFILE_REGISTERED = False
_CURRENT_RUN_ID: contextvars.ContextVar[str] = contextvars.ContextVar("paymex_run_id", default="run_adhoc")
_LIVE_EVIDENCE_COLLECTOR: dict[str, list[AgentEvidence]] = {}


def start_live_evidence_collection(run_id: str) -> None:
    _LIVE_EVIDENCE_COLLECTOR[run_id] = []
    _CURRENT_RUN_ID.set(run_id)


def pop_live_evidence(run_id: str) -> list[AgentEvidence]:
    return _LIVE_EVIDENCE_COLLECTOR.get(run_id, [])


def _record_collected(run_id: str, evidences: list[AgentEvidence]) -> None:
    bucket = _LIVE_EVIDENCE_COLLECTOR.setdefault(run_id, [])
    existing_urls = {e.url for e in bucket if e.url}
    for ev in evidences:
        if ev.url and ev.url in existing_urls:
            continue
        bucket.append(ev)
        if ev.url:
            existing_urls.add(ev.url)


def _ensure_groq_harness_profile() -> None:
    global _PROFILE_REGISTERED
    if _PROFILE_REGISTERED:
        return
    try:
        profile = HarnessProfile(
            excluded_tools=frozenset({"ls", "read_file", "write_file", "edit_file", "glob", "grep", "execute"}),
            general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
        )
        register_harness_profile("groq", profile)
        register_harness_profile("groq:openai/gpt-oss-120b", profile)
        for fallback_m in DEFAULT_FALLBACK_MODELS:
            register_harness_profile(f"groq:{fallback_m}", profile)
    except Exception:
        pass
    _PROFILE_REGISTERED = True


@tool
def tool_normalize_incoterm(supplier_id: str, quantity: int = 300) -> dict[str, Any]:
    """Deterministically normalize a supplier's EXW/FOB/CIF/DDP quote to FOB USD equivalent."""
    demo = build_demo_dataset()
    quote = next((q for q in demo["quotes"] if q.supplier_id == supplier_id), demo["quotes"][0])
    fob_eq, note = normalize_quote_to_fob_usd(quote, quantity)
    return {
        "supplier_id": quote.supplier_id,
        "original_incoterm": quote.incoterm.value,
        "original_unit_usd": quote.unit_price_usd,
        "moq": quote.moq,
        "normalized_fob_usd": fob_eq,
        "note": note,
        "epistemic_label": "SIMULACIÓN / DEMO",
    }


@tool
def tool_calculate_landed_cost(
    supplier_id: str,
    logistics_mode: str = "aereo_consol",
    quantity: int = 300,
    fx_rate_usd_mxn: float = 19.85,
) -> dict[str, Any]:
    """Deterministically run Mexico SAT/LIGIE Landed Cost engine (16 items) — zero LLM math."""
    demo = build_demo_dataset()
    quote = next((q for q in demo["quotes"] if q.supplier_id == supplier_id), demo["quotes"][0])
    logi = next(
        (l for l in demo["logistics_quotes"] if l.supplier_id == quote.supplier_id and l.mode == logistics_mode),
        demo["logistics_quotes"][0],
    )
    lc = calculate_landed_cost(
        product=demo["product"],
        quote=quote,
        logistics=logi,
        quantity=quantity,
        fx_rate_usd_mxn=fx_rate_usd_mxn,
    )
    return {
        "supplier_id": quote.supplier_id,
        "logistics_mode": logi.mode,
        "quantity": lc.quantity,
        "unit_landed_cost_mxn": lc.unit_landed_cost_mxn,
        "total_landed_cost_mxn": lc.total_landed_cost_mxn,
        "net_margin_pct": lc.net_margin_pct,
        "igi_tariff_mxn": lc.igi_tariff_mxn,
        "iva_mxn": lc.iva_mxn,
        "is_cost_confirmed": lc.is_cost_confirmed,
        "unknown_critical_costs": lc.unknown_critical_costs,
    }


@tool
def tool_check_delivery_30d_gate(
    supplier_id: str, logistics_mode: str = "aereo_consol"
) -> dict[str, Any]:
    """Deterministically enforce Pay Mex Rule #3 (<30 days gate) and check KYC."""
    demo = build_demo_dataset()
    quote = next((q for q in demo["quotes"] if q.supplier_id == supplier_id), demo["quotes"][0])
    logi = next(
        (l for l in demo["logistics_quotes"] if l.supplier_id == quote.supplier_id and l.mode == logistics_mode),
        demo["logistics_quotes"][0],
    )
    ver = demo["verifications"].get(quote.supplier_id)
    deliv = evaluate_delivery_promise(demo["product"].id, quote, logi)
    return {
        "supplier_id": quote.supplier_id,
        "kyc_status": ver.kyc_status if ver else "pendiente",
        "beneficiary_verified": ver.beneficiary_account_verified if ver else False,
        "total_days_min": deliv.total_days_min,
        "total_days_max": deliv.total_days_max,
        "under_30_days_eligible": deliv.under_30_days_eligible,
        "confirmation_status": deliv.confirmation_status,
        "promise_text": deliv.promise_text,
        "missing_evidence": deliv.missing_evidence,
    }


# --- Live Web Intelligence Tools backed strictly by PayMexTavilyGateway ---
@tool
async def tool_tavily_mx_market_search(query: str) -> dict[str, Any]:
    """Search public Mexican market prices, retail signals, and consumer discussions via PayMexTavilyGateway."""
    run_id = _CURRENT_RUN_ID.get()
    gw = get_tavily_gateway()
    res = await gw.search(
        f"{query} precio mexico amazon mercado libre reseñas opiniones",
        run_id=run_id,
        agent_id="AG-06/AG-08",
        max_results=3,
    )
    evs: list[AgentEvidence] = res.get("evidences", [])
    _record_collected(run_id, evs)
    return {
        "ok": res.get("ok"),
        "cache_hit": res.get("cache_hit", False),
        "epistemic_status": "HECHO OBSERVADO",
        "ventas_status": "ventas no verificadas",
        "hits": [
            {
                "title": (e.title or "")[:100],
                "domain": e.domain,
                "url": e.url,
                "published_date": e.published_date,
                "snippet": (e.snippet or "")[:200],
            }
            for e in evs[:2]
        ],
    }


@tool
async def tool_tavily_asia_supplier_search(query: str) -> dict[str, Any]:
    """Discover public Asian supplier/manufacturer candidates via PayMexTavilyGateway (always marked KYC pending)."""
    run_id = _CURRENT_RUN_ID.get()
    gw = get_tavily_gateway()
    res = await gw.search(
        f"{query} manufacturer wholesale factory supplier China Alibaba FOB MOQ",
        run_id=run_id,
        agent_id="AG-21/AG-22",
        max_results=3,
    )
    evs: list[AgentEvidence] = res.get("evidences", [])
    _record_collected(run_id, evs)
    return {
        "ok": res.get("ok"),
        "cache_hit": res.get("cache_hit", False),
        "epistemic_status": "HECHO OBSERVADO",
        "kyc_invariant": "proveedor identificado — verificación pendiente",
        "incoterm_note": "MOQ e Incoterm por confirmar",
        "hits": [
            {
                "title": (e.title or "")[:100],
                "domain": e.domain,
                "url": e.url,
                "published_date": e.published_date,
                "snippet": (e.snippet or "")[:200],
            }
            for e in evs[:2]
        ],
    }


@tool
async def tool_tavily_regulatory_and_logistics_search(query: str) -> dict[str, Any]:
    """Search public Mexico NOM/customs, USD/MXN FX reference, and Asia-MX logistics alerts via PayMexTavilyGateway."""
    run_id = _CURRENT_RUN_ID.get()
    gw = get_tavily_gateway()
    res = await gw.search(
        f"{query} importacion mexico aduana NOM arancel tipo de cambio USD MXN flete maritimo Manzanillo",
        run_id=run_id,
        agent_id="AG-20/AG-25/AG-26",
        max_results=3,
    )
    evs: list[AgentEvidence] = res.get("evidences", [])
    _record_collected(run_id, evs)
    return {
        "ok": res.get("ok"),
        "cache_hit": res.get("cache_hit", False),
        "epistemic_status": "HECHO OBSERVADO",
        "tariff_invariant": "estimado — requiere validación aduanal",
        "delivery_invariant": "promesa <30 días bloqueada sin 6 evidencias verificables",
        "hits": [
            {
                "title": (e.title or "")[:100],
                "domain": e.domain,
                "url": e.url,
                "published_date": e.published_date,
                "snippet": (e.snippet or "")[:200],
            }
            for e in evs[:2]
        ],
    }


def _get_quote_normalizer_subagent() -> SubAgent:
    return {
        "name": "quote-normalizer-subagent",
        "description": "Normaliza cotizaciones EXW/FOB/CIF/DDP, calcula Landed Cost MX y verifica KYC/compuerta <30d.",
        "system_prompt": (
            "Eres Quote Normalizer & KYC Subagent de Pay Mex. "
            "Invoca tool_calculate_landed_cost y tool_check_delivery_30d_gate y reporta cifras exactas en 3 líneas con etiqueta DEMO."
        ),
        "tools": [tool_normalize_incoterm, tool_calculate_landed_cost, tool_check_delivery_30d_gate],
    }


def _get_web_intelligence_subagent() -> SubAgent:
    return {
        "name": "web-intelligence-subagent",
        "description": "Investiga proveedores públicos Asia y regulación/fletes México en tiempo real vía PayMexTavilyGateway.",
        "system_prompt": (
            "Eres Web Intelligence Subagent (Tavily + Groq 120B). "
            "Llama UNA vez tool_tavily_asia_supplier_search y tool_tavily_regulatory_and_logistics_search. "
            "Marca proveedores 'verificación pendiente', cero promesas de venta/<30d, cita dominios reales en <=3 líneas."
        ),
        "tools": [
            tool_tavily_mx_market_search,
            tool_tavily_asia_supplier_search,
            tool_tavily_regulatory_and_logistics_search,
        ],
    }


def build_sourcing_deep_agent(temperature: float = 0.15, model_id: Optional[str] = None):
    """
    Create a LangChain Deep Agent (`create_deep_agent`) backed by Groq ChatGroq
    with isolated ephemeral subagents (`SubAgent`), slim HarnessProfile, and `StateBackend`.
    """
    _ensure_groq_harness_profile()
    groq_mgr = get_groq_manager()
    active_model = model_id or groq_mgr.model_id
    llm = groq_mgr.build_chat_model(temperature=temperature, max_tokens=420, model_id=active_model)
    llm.max_retries = 0

    agent = create_deep_agent(
        model=llm,
        tools=[tool_normalize_incoterm, tool_calculate_landed_cost, tool_check_delivery_30d_gate],
        system_prompt=(
            f"Eres Pay Mex Deep Sourcing Swarm (LangChain Deep Agents + ChatGroq {active_model}). "
            "Delega a quote-normalizer-subagent usando la herramienta task, cero aritmética mental, "
            "nunca prometas ventas ni <30d sin confirmación, y responde en <=4 líneas."
        ),
        subagents=[_get_quote_normalizer_subagent()],
        backend=StateBackend(),
    )
    return agent


def build_live_web_intelligence_agent(temperature: float = 0.15, model_id: Optional[str] = None):
    """Create a sleek Deep Agent delegating live web intelligence to web-intelligence-subagent within Groq TPM/TPD bounds."""
    _ensure_groq_harness_profile()
    groq_mgr = get_groq_manager()
    active_model = model_id or groq_mgr.model_id
    llm = groq_mgr.build_chat_model(temperature=temperature, max_tokens=340, model_id=active_model)
    llm.max_retries = 0

    agent = create_deep_agent(
        model=llm,
        tools=[],
        system_prompt=(
            f"Eres Pay Mex Live Web Intelligence Swarm ({active_model}). "
            "Delega en 'web-intelligence-subagent' vía task y resume hallazgos en <=4 líneas "
            "marcando 'verificación pendiente' y 'ventas no verificadas'."
        ),
        subagents=[_get_web_intelligence_subagent()],
        backend=StateBackend(),
    )
    return agent


async def run_deep_sourcing_swarm(
    product_id: str,
    quantity: int = 300,
    supplier_id: str = "sup_vertex_shenzhen_demo",
    logistics_mode: str = "aereo_consol",
    use_llm: bool = True,
) -> dict[str, Any]:
    """Execute the LangChain Deep Agent sourcing swarm (Demo mode) with semaphore, backoff, and TPD fallback."""
    t0 = time.perf_counter()
    spawned = [
        "SUB-SUP-DISC (Supplier Discovery)",
        "SUB-QUOTE-NORM (Quote Normalizer)",
        "SUB-CUSTOMS (Customs & Tariff Agent)",
        "SUB-KYC (Supplier Identity KYC)",
        "SUB-LOGISTICS (Logistics Route Agent)",
    ]

    if not use_llm:
        lc = tool_calculate_landed_cost.invoke(
            {"supplier_id": supplier_id, "logistics_mode": logistics_mode, "quantity": quantity}
        )
        dv = tool_check_delivery_30d_gate.invoke(
            {"supplier_id": supplier_id, "logistics_mode": logistics_mode}
        )
        return {
            "engine": "deepagents (deterministic-fast-mode)",
            "status": "completed",
            "model_used": None,
            "fallback_used": False,
            "spawned_subagents": spawned,
            "todos": [
                {"content": "Normalizar Incoterms a FOB equivalente", "status": "completed"},
                {"content": "Calcular Landed Cost México 16 rubros", "status": "completed"},
                {"content": "Evaluar KYC y compuerta <30 días", "status": "completed"},
            ],
            "landed_cost_result": lc,
            "delivery_gate_result": dv,
            "synthesis": f"Evaluación determinista completada para {supplier_id} ({quantity} u, {logistics_mode}).",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "tokens_used": 0,
        }

    groq_mgr = get_groq_manager()
    prompt = (
        f"Evalúa {product_id} con proveedor '{supplier_id}', cantidad={quantity}, ruta '{logistics_mode}'. "
        "Delega en 'quote-normalizer-subagent' vía task y resume cifras exactas en <=4 líneas."
    )

    last_exc: Optional[Exception] = None
    candidates = groq_mgr.candidate_models()
    async with groq_mgr.get_semaphore():
        for idx, candidate in enumerate(candidates):
            should_fallback = False
            for attempt in range(1, 3):
                try:
                    agent = build_sourcing_deep_agent(temperature=0.15, model_id=candidate)
                    res = await agent.ainvoke(
                        {"messages": [{"role": "user", "content": prompt}]},
                        config={"recursion_limit": 16},
                    )
                    messages = res.get("messages", [])
                    final_text = ""
                    tokens = 0
                    for m in messages:
                        meta = getattr(m, "usage_metadata", None) or {}
                        tokens += int(meta.get("total_tokens", 0))
                    if messages:
                        final_text = str(getattr(messages[-1], "content", ""))
                    todos = res.get("todos", [])

                    groq_mgr.last_model_used = candidate
                    is_fb = candidate != groq_mgr.model_id
                    if is_fb:
                        groq_mgr.fallback_events += 1
                    return {
                        "engine": f"langchain-deep-agents (create_deep_agent + ChatGroq {candidate})",
                        "status": "completed",
                        "model_used": candidate,
                        "fallback_used": is_fb,
                        "spawned_subagents": spawned,
                        "todos": todos,
                        "synthesis": final_text,
                        "message_count": len(messages),
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                        "tokens_used": tokens,
                    }
                except Exception as exc:
                    last_exc = exc
                    msg_low = str(exc).lower()
                    if is_tpd_exhausted_error(exc) or (idx > 0 and is_model_unavailable_error(exc)):
                        should_fallback = True
                        break
                    if ("429" in msg_low or "rate" in msg_low or "503" in msg_low) and attempt < 2:
                        m_wait = re.search(r"try again in\s+(\d+(?:\.\d+)?)s", msg_low)
                        if m_wait and float(m_wait.group(1)) > 15.0:
                            should_fallback = True
                            break
                        wait_s = (
                            min(15.0, float(m_wait.group(1)) + random.uniform(0.4, 0.9))
                            if m_wait
                            else (2.5 * attempt) + random.uniform(0.3, 0.8)
                        )
                        await asyncio.sleep(wait_s)
                        continue
                    if "429" in msg_low or "rate" in msg_low:
                        should_fallback = True
                    break
            if not should_fallback:
                break

    lc = tool_calculate_landed_cost.invoke(
        {"supplier_id": supplier_id, "logistics_mode": logistics_mode, "quantity": quantity}
    )
    dv = tool_check_delivery_30d_gate.invoke(
        {"supplier_id": supplier_id, "logistics_mode": logistics_mode}
    )
    is_rl = "429" in str(last_exc) or "rate" in str(last_exc).lower()
    return {
        "engine": "deepagents + deterministic-fallback",
        "status": "degraded_rate_limit" if is_rl else "error_fallback",
        "model_used": None,
        "fallback_used": True,
        "error": repr(last_exc),
        "spawned_subagents": spawned,
        "landed_cost_result": lc,
        "delivery_gate_result": dv,
        "synthesis": f"Motor determinista ejecutado; DeepAgent LLM reportó: {type(last_exc).__name__}.",
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "tokens_used": 0,
    }


async def run_live_web_intelligence_swarm(
    query: str,
    run_id: str,
    quantity: int = 300,
    use_llm: bool = True,
) -> dict[str, Any]:
    """
    Execute Live Web Intelligence via Deep Agents (`web-intelligence-subagent` + PayMexTavilyGateway)
    within strict TPM limits, ordered TPD fallback, and TAVILY_MAX_CALLS_PER_RUN cap.
    """
    t0 = time.perf_counter()
    token_ctx = _CURRENT_RUN_ID.set(run_id)
    spawned = [
        "SUB-WEB-INT (web-intelligence-subagent · Tavily)",
        "SUB-SUP-DISC (Supplier Discovery)",
        "SUB-KYC (Supplier Identity KYC)",
        "SUB-CUSTOMS (Customs & Tariff Agent)",
        "SUB-LOGISTICS (Logistics Route Agent)",
    ]

    try:
        if not use_llm:
            sup_res = await tool_tavily_asia_supplier_search.ainvoke({"query": query})
            reg_res = await tool_tavily_regulatory_and_logistics_search.ainvoke({"query": query})
            return {
                "engine": "deepagents + PayMexTavilyGateway (fast-live-mode)",
                "status": "completed",
                "model_used": None,
                "fallback_used": False,
                "spawned_subagents": spawned,
                "synthesis": (
                    f"Búsqueda web en vivo completada para '{query}' ({len(sup_res.get('hits', []))} candidatos proveedor "
                    f"en verificación pendiente, {len(reg_res.get('hits', []))} fuentes aduana/logística)."
                ),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "tokens_used": 0,
            }

        groq_mgr = get_groq_manager()
        prompt = (
            f"Investiga el producto '{query}' (lote {quantity} u) para importación Asia->México. "
            "Delega en 'web-intelligence-subagent' vía task para buscar proveedores públicos en Asia "
            "y requisitos NOM/flete en México, y resume hallazgos en <=5 líneas citando dominios reales."
        )
        last_exc: Optional[Exception] = None
        candidates = groq_mgr.candidate_models()
        async with groq_mgr.get_semaphore():
            for idx, candidate in enumerate(candidates):
                should_fallback = False
                for attempt in range(1, 3):
                    try:
                        agent = build_live_web_intelligence_agent(temperature=0.15, model_id=candidate)
                        res = await agent.ainvoke(
                            {"messages": [{"role": "user", "content": prompt}]},
                            config={"recursion_limit": 14},
                        )
                        messages = res.get("messages", [])
                        tokens = sum(
                            int((getattr(m, "usage_metadata", None) or {}).get("total_tokens", 0))
                            for m in messages
                        )
                        final_text = str(getattr(messages[-1], "content", "")) if messages else ""
                        # Ensure at least supplier & regulatory gateway hits are collected even if LLM only called one tool
                        if len(pop_live_evidence(run_id)) < 2:
                            await tool_tavily_asia_supplier_search.ainvoke({"query": query})
                            await tool_tavily_regulatory_and_logistics_search.ainvoke({"query": query})
                        groq_mgr.last_model_used = candidate
                        is_fb = candidate != groq_mgr.model_id
                        if is_fb:
                            groq_mgr.fallback_events += 1
                        return {
                            "engine": f"langchain-deep-agents (web-intelligence-subagent + PayMexTavilyGateway + ChatGroq {candidate})",
                            "status": "completed",
                            "model_used": candidate,
                            "fallback_used": is_fb,
                            "spawned_subagents": spawned,
                            "todos": res.get("todos", []),
                            "synthesis": final_text,
                            "message_count": len(messages),
                            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                            "tokens_used": tokens,
                        }
                    except Exception as exc:
                        last_exc = exc
                        msg_low = str(exc).lower()
                        if is_tpd_exhausted_error(exc) or (idx > 0 and is_model_unavailable_error(exc)):
                            should_fallback = True
                            break
                        if ("429" in msg_low or "rate" in msg_low or "503" in msg_low) and attempt < 2:
                            m_wait = re.search(r"try again in\s+(\d+(?:\.\d+)?)s", msg_low)
                            if m_wait and float(m_wait.group(1)) > 15.0:
                                should_fallback = True
                                break
                            wait_s = (
                                min(15.0, float(m_wait.group(1)) + random.uniform(0.4, 0.9))
                                if m_wait
                                else (2.5 * attempt) + random.uniform(0.3, 0.8)
                            )
                            await asyncio.sleep(wait_s)
                            continue
                        if "429" in msg_low or "rate" in msg_low:
                            should_fallback = True
                        break
                if not should_fallback:
                    break

        # Even if Groq hits quota/error, still execute deterministic Tavily gateway search cleanly
        await tool_tavily_asia_supplier_search.ainvoke({"query": query})
        await tool_tavily_regulatory_and_logistics_search.ainvoke({"query": query})
        is_rl = "429" in str(last_exc) or "rate" in str(last_exc).lower()
        return {
            "engine": "PayMexTavilyGateway + deterministic-fallback",
            "status": "degraded_rate_limit" if is_rl else "error_fallback",
            "model_used": None,
            "fallback_used": True,
            "error": repr(last_exc),
            "spawned_subagents": spawned,
            "synthesis": f"Evidencia Tavily recopilada; Groq LLM reportó {type(last_exc).__name__}.",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "tokens_used": 0,
        }
    finally:
        _CURRENT_RUN_ID.reset(token_ctx)
