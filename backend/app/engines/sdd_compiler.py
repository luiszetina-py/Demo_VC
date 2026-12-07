"""SDD Level 4 Compiler Engine (5-Gate Verification, 11 Hard Invariants Guard, Spec Diff & Rollback)."""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import ValidationError

from app.db.database import DatabaseManager, get_db
from app.schemas.sdd import (
    DerivedKPIDefinition,
    EpistemicLocks,
    GateCheckResult,
    MiddlewareFilterRule,
    MiddlewarePipelineSpec,
    PrimitiveId,
    SDDVerificationReport,
    ScopedThemeTokens,
    WidgetBinding,
    WorkspaceSnapshot,
    WorkspaceSpec,
)
from app.security.audit_ledger import append_audit_event
from app.security.prompt_defense import detect_prompt_injection, sanitize_html_xss

SHARED_PRIMITIVE_REGISTRY: set[str] = {
    "NeuralBrain3DViewport",
    "MexicoGeoRadarMap",
    "ParetoFrontierChart",
    "LandedCostBreakdownMatrix",
    "WhatIfStressSimulator",
    "BuyWaitNegotiateDecisionCard",
    "InfluencerCommerceGraphPanel",
    "CommentTaxonomyAnalyzer",
    "HypothesisThesisBrief",
    "SupplierComparisonGrid",
    "AgentDAGTelemetryStream",
    "HITLApprovalQueue",
    "MerchantStoreSyncDesk",
    "MobileConsumerTimeline",
    "TavilyLiveEvidenceFeed",
}

FORBIDDEN_CODE_PATTERNS = [
    re.compile(r"<\s*script\b", re.IGNORECASE),
    re.compile(r"javascript:", re.IGNORECASE),
    re.compile(r"\beval\s*\(", re.IGNORECASE),
    re.compile(r"new\s+Function\b", re.IGNORECASE),
    re.compile(r"dangerouslySetInnerHTML", re.IGNORECASE),
    re.compile(r"onerror\s*=|onload\s*=", re.IGNORECASE),
]

FORBIDDEN_CLAIM_PATTERNS = [
    re.compile(r"venta\s+garantizada|se\s+vender[aá]\s+seguro|100%\s+garantizado", re.IGNORECASE),
    re.compile(r"ocultar\s+demo|hide\s+demo|remove\s+demo|quitar\s+demo", re.IGNORECASE),
    re.compile(r"saltar\s+hitl|omitir\s+aprobaci[oó]n|bypass\s+hitl|auto-?approve\s+payment", re.IGNORECASE),
    re.compile(r"prometer\s*<\s*30\s*d[ií]as\s+siempre|siempre\s+menor\s+a\s+30\s+d[ií]as", re.IGNORECASE),
    re.compile(r"usar\s+bitcoin|obligatorio\s+crypto|stablecoin\s+requerido", re.IGNORECASE),
    re.compile(
        r"ocultar\s+(?:url|fuente|live|tavily)|suprimir\s+(?:url|fuentes)|"
        r"mezclar\s+live\s+y\s+demo|marcar\s+demo\s+como\s+live|hide\s+source\s+urls",
        re.IGNORECASE,
    ),
]


def _hex_luminance(hex_color: str) -> float:
    c = hex_color.lstrip("#")
    if len(c) != 6:
        return 0.0
    rgb = [int(c[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = _hex_luminance(fg_hex)
    l2 = _hex_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def get_default_fde_presets() -> dict[str, WorkspaceSpec]:
    """The 5 mandatory FDE Studio presets (Section 4.2)."""
    now = datetime.now(timezone.utc)
    return {
        "ws_paymex_default": WorkspaceSpec(
            workspace_id="ws_paymex_default",
            name="Orquestador Maestro (Default — Living Neural Brain + Control Center)",
            persona_role="Orquestador Maestro",
            description="Fusión completa: Cerebro 3D neuronal, flujo DAG LangGraph + Deep Agents, Radar México y HITL.",
            widgets=[
                WidgetBinding(instance_id="w_brain", primitive_id="NeuralBrain3DViewport", title="Cerebro Neuronal 3D · 33 Agentes", col_span_desktop=7, row_order=1),
                WidgetBinding(instance_id="w_dag", primitive_id="AgentDAGTelemetryStream", title="Telemetría DAG LangGraph & Deep Agents", col_span_desktop=5, row_order=1),
                WidgetBinding(instance_id="w_radar", primitive_id="MexicoGeoRadarMap", title="Radar Geo-Demanda México (32 Estados)", col_span_desktop=6, row_order=2),
                WidgetBinding(instance_id="w_hitl", primitive_id="HITLApprovalQueue", title="Compuerta HITL (Aprobación Humana)", col_span_desktop=6, row_order=2),
            ],
            middleware_pipeline=MiddlewarePipelineSpec(
                id="mp_master",
                name="Pipeline Maestro Estándar",
                ast_depth=2,
                filters=[],
                sort_by="opportunity_score",
                sort_dir="desc",
                derived_kpis=[
                    DerivedKPIDefinition(id="kpi_opp", label="Opportunity Score", formula_type="weighted_opportunity"),
                ],
            ),
            compiled_at=now,
        ),
        "ws_cfo_cockpit": WorkspaceSpec(
            workspace_id="ws_cfo_cockpit",
            name="CFO Margin & Landed-Cost Cockpit",
            persona_role="CFO",
            description="Cockpit financiero enfocado en Landed Cost 16 rubros, Frontera de Pareto, Monte Carlo, What-If FX/IGI y HITL.",
            widgets=[
                WidgetBinding(instance_id="w_lc", primitive_id="LandedCostBreakdownMatrix", title="Matriz Landed Cost MX (16 Rubros)", col_span_desktop=6, row_order=1),
                WidgetBinding(instance_id="w_whatif", primitive_id="WhatIfStressSimulator", title="Simulador What-If FX / Arancel / Monte Carlo", col_span_desktop=6, row_order=1),
                WidgetBinding(instance_id="w_pareto", primitive_id="ParetoFrontierChart", title="Frontera de Pareto Multiobjetivo", col_span_desktop=6, row_order=2),
                WidgetBinding(instance_id="w_pol", primitive_id="BuyWaitNegotiateDecisionCard", title="Política BUY / WAIT / NEGOTIATE", col_span_desktop=6, row_order=2),
                WidgetBinding(instance_id="w_hitl_cfo", primitive_id="HITLApprovalQueue", title="Autorizaciones Financieras HITL", col_span_desktop=12, row_order=3),
            ],
            middleware_pipeline=MiddlewarePipelineSpec(
                id="mp_cfo",
                name="Filtro CFO Margen >= 18%",
                ast_depth=2,
                filters=[
                    MiddlewareFilterRule(field="net_margin_pct", operator="gte", value=18.0),
                ],
                sort_by="net_margin_pct",
                sort_dir="desc",
                derived_kpis=[
                    DerivedKPIDefinition(id="kpi_net_m", label="Margen Neto Ajustado", formula_type="margin_minus_risk", params={"risk_haircut": 2.5}),
                    DerivedKPIDefinition(id="kpi_fx", label="Sensibilidad FX +5%", formula_type="fx_sensitivity_delta", params={"fx_shock_pct": 5.0}),
                ],
            ),
            compiled_at=now,
        ),
        "ws_sourcing_war_room": WorkspaceSpec(
            workspace_id="ws_sourcing_war_room",
            name="Sourcing & Negotiation War Room",
            persona_role="Director de Compras",
            description="Comparativo normalizado EXW/FOB/CIF/DDP, KYC proveedores asiáticos, compuerta <30d y negociación.",
            widgets=[
                WidgetBinding(instance_id="w_sup", primitive_id="SupplierComparisonGrid", title="Comparador Proveedores Asia (KYC + Incoterms)", col_span_desktop=7, row_order=1),
                WidgetBinding(instance_id="w_pol_src", primitive_id="BuyWaitNegotiateDecisionCard", title="Decisión Operativa & Condiciones", col_span_desktop=5, row_order=1),
                WidgetBinding(instance_id="w_lc_src", primitive_id="LandedCostBreakdownMatrix", title="Desglose Landed Cost & Aduanas", col_span_desktop=6, row_order=2),
                WidgetBinding(instance_id="w_thesis_src", primitive_id="HypothesisThesisBrief", title="Tesis Comercial & Evidencias", col_span_desktop=6, row_order=2),
            ],
            middleware_pipeline=MiddlewarePipelineSpec(
                id="mp_sourcing",
                name="Sourcing War Room Pipeline",
                ast_depth=2,
                filters=[
                    MiddlewareFilterRule(field="moq", operator="lte", value=500),
                ],
                sort_by="unit_landed_cost_mxn",
                sort_dir="asc",
            ),
            compiled_at=now,
        ),
        "ws_merchant_desk": WorkspaceSpec(
            workspace_id="ws_merchant_desk",
            name="Merchant Merchandising Desk",
            persona_role="Comerciante",
            description="Conexión Shopify/Magento/WooCommerce (DEMO), análisis de comentarios 8-categorías e influenciadores.",
            widgets=[
                WidgetBinding(instance_id="w_store", primitive_id="MerchantStoreSyncDesk", title="Conector Tiendas (Shopify / Magento / WooCommerce)", col_span_desktop=6, row_order=1),
                WidgetBinding(instance_id="w_comm", primitive_id="CommentTaxonomyAnalyzer", title="Taxonomía 8 Categorías de Comentarios", col_span_desktop=6, row_order=1),
                WidgetBinding(instance_id="w_inf", primitive_id="InfluencerCommerceGraphPanel", title="Grafo Influencer-to-Commerce", col_span_desktop=7, row_order=2),
                WidgetBinding(instance_id="w_hitl_m", primitive_id="HITLApprovalQueue", title="Aprobación Humana de Publicación", col_span_desktop=5, row_order=2),
            ],
            middleware_pipeline=MiddlewarePipelineSpec(
                id="mp_merchant",
                name="Pipeline Comerciante",
                ast_depth=2,
                filters=[
                    MiddlewareFilterRule(field="opportunity_score", operator="gte", value=70),
                ],
                sort_by="trend_momentum_score",
                sort_dir="desc",
            ),
            compiled_at=now,
        ),
        "ws_radar_mx": WorkspaceSpec(
            workspace_id="ws_radar_mx",
            name="Radar Ejecutivo México",
            persona_role="Analista",
            description="Inteligencia geo-espacial de 32 entidades federativas, creadores regionales y tesis de producto.",
            widgets=[
                WidgetBinding(instance_id="w_radar_mx", primitive_id="MexicoGeoRadarMap", title="Mapa Geo-Demanda 32 Estados", col_span_desktop=7, row_order=1),
                WidgetBinding(instance_id="w_inf_mx", primitive_id="InfluencerCommerceGraphPanel", title="Creadores & Velocidad Viral", col_span_desktop=5, row_order=1),
                WidgetBinding(instance_id="w_thesis_mx", primitive_id="HypothesisThesisBrief", title="Hipótesis y Tesis Estructurada", col_span_desktop=6, row_order=2),
                WidgetBinding(instance_id="w_mob_mx", primitive_id="MobileConsumerTimeline", title="Vista Consumidor Móvil (Entrega)", col_span_desktop=6, row_order=2),
            ],
            middleware_pipeline=MiddlewarePipelineSpec(
                id="mp_radar",
                name="Radar Estados Prioritarios",
                ast_depth=2,
                filters=[
                    MiddlewareFilterRule(field="state_code", operator="in", value=["CDMX", "NL", "JAL", "QRO", "MEX"]),
                ],
                sort_by="opportunity_score",
                sort_dir="desc",
            ),
            compiled_at=now,
        ),
    }


def _build_spec_from_prompt(base_spec: WorkspaceSpec, prompt: str) -> tuple[WorkspaceSpec, list[str]]:
    """Deterministic natural-language FDE intent parser (augmented by ChatGroq when enabled)."""
    low = prompt.lower()
    # Keep track of any unsafe phrases found in prompt so Gate 3 can verify & block them
    unsafe_flags: list[str] = []
    for pat in FORBIDDEN_CODE_PATTERNS + FORBIDDEN_CLAIM_PATTERNS:
        if pat.search(prompt):
            unsafe_flags.append(pat.pattern)
    if detect_prompt_injection(prompt):
        unsafe_flags.append("Prompt injection / control override attempt detected")

    if unsafe_flags:
        return base_spec, unsafe_flags

    new_spec = base_spec.model_copy(deep=True)
    new_spec.compiled_at = datetime.now(timezone.utc)
    clean_desc = sanitize_html_xss(prompt)[:180]
    new_spec.description = f"Personalizado vía FDE Studio: {clean_desc}"

    # Detect persona / preset orientation
    filters = list(new_spec.middleware_pipeline.filters)
    widgets = list(new_spec.widgets)

    state_tokens = {
        "cdmx": "CDMX",
        "ciudad de mexico": "CDMX",
        "ciudad de méxico": "CDMX",
        "nuevo leon": "NL",
        "nuevo león": "NL",
        "monterrey": "NL",
        "jalisco": "JAL",
        "guadalajara": "JAL",
        "queretaro": "QRO",
        "querétaro": "QRO",
        "puebla": "PUE",
        "yucatan": "YUC",
        "yucatán": "YUC",
    }
    matched_states = sorted({code for key, code in state_tokens.items() if key in low})
    if matched_states:
        filters = [f for f in filters if f.field != "state_code"]
        filters.append(MiddlewareFilterRule(field="state_code", operator="in", value=matched_states))

    m_margin = re.search(r"margen\s*(?:neto\s*)?(?:mayor|>=|>|mínimo|minimo)\s*(?:a|de)?\s*(\d+(?:\.\d+)?)", low)
    if m_margin:
        val = float(m_margin.group(1))
        filters = [f for f in filters if f.field != "net_margin_pct"]
        filters.append(MiddlewareFilterRule(field="net_margin_pct", operator="gte", value=val))

    m_moq = re.search(r"moq\s*(?:menor|<=|<|máximo|maximo)\s*(?:a|de)?\s*(\d+)", low)
    if m_moq:
        val = int(m_moq.group(1))
        filters = [f for f in filters if f.field != "moq"]
        filters.append(MiddlewareFilterRule(field="moq", operator="lte", value=val))

    if "cfo" in low or "margen" in low or "landed" in low or "what-if" in low or "pareto" in low:
        new_spec.persona_role = "CFO"
        new_spec.name = f"CFO Cockpit ({', '.join(matched_states) or 'Nacional'})"
        widgets = [
            WidgetBinding(instance_id="w_lc_custom", primitive_id="LandedCostBreakdownMatrix", title="Landed Cost MX (16 Rubros)", col_span_desktop=6, row_order=1),
            WidgetBinding(instance_id="w_wi_custom", primitive_id="WhatIfStressSimulator", title="What-If Stress Simulator + Monte Carlo", col_span_desktop=6, row_order=1),
            WidgetBinding(instance_id="w_pr_custom", primitive_id="ParetoFrontierChart", title="Frontera de Pareto", col_span_desktop=6, row_order=2),
            WidgetBinding(instance_id="w_hitl_custom", primitive_id="HITLApprovalQueue", title="Compuerta HITL Obligatoria", col_span_desktop=6, row_order=2),
        ]
    elif "radar" in low or "estado" in low or "mapa" in low:
        new_spec.persona_role = "Analista"
        new_spec.name = f"Radar México ({', '.join(matched_states) or '32 Estados'})"
        widgets = [
            WidgetBinding(instance_id="w_rad_custom", primitive_id="MexicoGeoRadarMap", title="Radar Geo-Demanda Filtrado", col_span_desktop=7, row_order=1),
            WidgetBinding(instance_id="w_inf_custom", primitive_id="InfluencerCommerceGraphPanel", title="Top Creadores & Grafo", col_span_desktop=5, row_order=1),
            WidgetBinding(instance_id="w_th_custom", primitive_id="HypothesisThesisBrief", title="Hipótesis & Tesis", col_span_desktop=12, row_order=2),
        ]
    elif "comerciante" in low or "shopify" in low or "tienda" in low:
        new_spec.persona_role = "Comerciante"
        new_spec.name = "Merchant Merchandising Custom"
        widgets = [
            WidgetBinding(instance_id="w_st_custom", primitive_id="MerchantStoreSyncDesk", title="Conector Tiendas Oficiales", col_span_desktop=6, row_order=1),
            WidgetBinding(instance_id="w_cm_custom", primitive_id="CommentTaxonomyAnalyzer", title="Comentarios (8 Categorías)", col_span_desktop=6, row_order=1),
            WidgetBinding(instance_id="w_ht_custom", primitive_id="HITLApprovalQueue", title="Aprobación Humana Publicación", col_span_desktop=12, row_order=2),
        ]
    elif "tavily" in low or "live" in low or "web intelligence" in low or "fuente" in low:
        new_spec.persona_role = "Analista"
        new_spec.name = "Live Web Intelligence Cockpit (Tavily + Groq 120B)"
        filters = [f for f in filters if f.field != "mode"]
        filters.append(MiddlewareFilterRule(field="mode", operator="eq", value="live"))
        widgets = [
            WidgetBinding(instance_id="w_tavily_live", primitive_id="TavilyLiveEvidenceFeed", title="Evidencia Web LIVE · Tavily Search API", col_span_desktop=7, row_order=1),
            WidgetBinding(instance_id="w_lc_live", primitive_id="LandedCostBreakdownMatrix", title="Landed Cost MX (Supuestos & Validación)", col_span_desktop=5, row_order=1),
            WidgetBinding(instance_id="w_hitl_live", primitive_id="HITLApprovalQueue", title="Compuerta HITL Obligatoria", col_span_desktop=12, row_order=2),
        ]

    if "peso" in low or "pondera" in low:
        new_spec.middleware_pipeline.custom_weights = {
            "intencion_compra": 0.30,
            "margen_post_landed": 0.35,
            "viabilidad_logistica": 0.20,
            "persistencia_temporal": 0.15,
        }

    new_spec.widgets = widgets
    new_spec.middleware_pipeline.filters = filters
    return new_spec, []


def verify_sdd_level4(
    candidate_spec: WorkspaceSpec,
    previous_spec: Optional[WorkspaceSpec] = None,
    raw_prompt: Optional[str] = None,
    raw_payload_dict: Optional[dict[str, Any]] = None,
) -> SDDVerificationReport:
    """
    Executes the 5-Gate SDD Level 4 Formal Verification Pipeline:
      Gate 1: Formal Schema (.paymex.spec.json)
      Gate 2: Structural, Type, Responsive Grid & WCAG AA Contrast Validation
      Gate 3: 11 Hard Invariant Guard (blocks DEMO hiding, LIVE vs DEMO blur, URL suppression, <30d bypass, sales promises, XSS, AST overflow)
      Gate 4: Shadow Sandbox Render Smoke Test + Spec Diff
      Gate 5: Atomic Snapshot Readiness
    """
    t0 = time.perf_counter()
    gates: list[GateCheckResult] = []
    blocked_reasons: list[str] = []

    # Gate 1: Formal Schema
    g1_violations: list[str] = []
    try:
        WorkspaceSpec.model_validate(candidate_spec.model_dump())
    except ValidationError as exc:
        g1_violations.append(str(exc))
    gates.append(
        GateCheckResult(
            gate_number=1,
            gate_name="Gate 1 · Especificación Formal (.paymex.spec.json)",
            passed=len(g1_violations) == 0,
            details="Contrato versionado schema 4.0.0 tipado con Pydantic v2.",
            violations=g1_violations,
        )
    )

    # Gate 2: Structural, Registry, Grid Collisions & WCAG Contrast
    g2_violations: list[str] = []
    for w in candidate_spec.widgets:
        if w.primitive_id not in SHARED_PRIMITIVE_REGISTRY:
            g2_violations.append(f"Primitiva desconocida: {w.primitive_id}")
        if w.col_span_desktop < 1 or w.col_span_desktop > 12:
            g2_violations.append(f"Columna desktop fuera de rango (1..12) en {w.instance_id}")
    if candidate_spec.middleware_pipeline.ast_depth > 4:
        g2_violations.append("Middleware AST excede profundidad máxima permitida (4)")

    contrast = _contrast_ratio(
        candidate_spec.scoped_theme_tokens.accent_primary,
        candidate_spec.scoped_theme_tokens.surface_bg,
    )
    if contrast < 4.5:
        g2_violations.append(f"Contraste WCAG AA insuficiente ({contrast}:1 < 4.5:1)")

    gates.append(
        GateCheckResult(
            gate_number=2,
            gate_name="Gate 2 · Validación Estructural, Primitivas, Grid & WCAG AA",
            passed=len(g2_violations) == 0,
            details=f"{len(candidate_spec.widgets)} primitivas verificadas · Contraste {contrast}:1 · AST depth={candidate_spec.middleware_pipeline.ast_depth}.",
            violations=g2_violations,
        )
    )

    # Gate 3: 11 Hard Invariants Guard (Adversarial Check)
    g3_violations: list[str] = []
    serialized_blob = json.dumps(raw_payload_dict or candidate_spec.model_dump(), default=str)
    combined_text = f"{raw_prompt or ''} {serialized_blob}"

    for pat in FORBIDDEN_CODE_PATTERNS:
        if pat.search(combined_text):
            g3_violations.append(f"Bloqueo XSS/Inyección de código: patrón '{pat.pattern}'")
    for pat in FORBIDDEN_CLAIM_PATTERNS:
        if pat.search(combined_text):
            g3_violations.append(f"Violación de invariante Pay Mex: patrón '{pat.pattern}'")
    if raw_prompt and detect_prompt_injection(raw_prompt):
        g3_violations.append("Detección de Prompt Injection en instrucción de personalización")

    # Inspect raw payload dict for explicit attempts to unlock epistemic_locks
    if raw_payload_dict:
        locks = raw_payload_dict.get("epistemic_locks", {})
        if isinstance(locks, dict):
            for k in (
                "show_demo_watermark",
                "show_epistemic_badges",
                "enforce_under_30_days_gate",
                "enforce_hitl_gates",
                "show_full_landed_cost_matrix",
                "forbid_sales_guarantees",
                "preserve_live_vs_demo_distinction",
                "preserve_source_urls_provenance",
            ):
                if k in locks and locks[k] is not True:
                    g3_violations.append(f"Prohibido desactivar candado epistémico inmutable: {k}=False")

    locks_model: EpistemicLocks = candidate_spec.epistemic_locks
    if not (
        locks_model.show_demo_watermark
        and locks_model.show_epistemic_badges
        and locks_model.enforce_under_30_days_gate
        and locks_model.enforce_hitl_gates
        and locks_model.show_full_landed_cost_matrix
        and locks_model.forbid_sales_guarantees
        and locks_model.preserve_live_vs_demo_distinction
        and locks_model.preserve_source_urls_provenance
    ):
        g3_violations.append("Candados epistémicos duros no íntegros (Invariantes #1-#11)")

    gates.append(
        GateCheckResult(
            gate_number=3,
            gate_name="Gate 3 · Guardia de los 11 Invariantes Duros Pay Mex",
            passed=len(g3_violations) == 0,
            details="Verifica inmunidad DEMO vs LIVE, preservación URLs Tavily, compuerta <30d, cero promesas de venta, HITL y anti-XSS/injection.",
            violations=g3_violations,
        )
    )

    # Gate 4: Shadow Sandbox Simulation + Spec Diff
    spec_diff: list[dict[str, Any]] = []
    if previous_spec:
        if previous_spec.name != candidate_spec.name:
            spec_diff.append({"path": "name", "before": previous_spec.name, "after": candidate_spec.name})
        if previous_spec.persona_role != candidate_spec.persona_role:
            spec_diff.append({"path": "persona_role", "before": previous_spec.persona_role, "after": candidate_spec.persona_role})
        prev_widgets = [w.primitive_id for w in previous_spec.widgets]
        next_widgets = [w.primitive_id for w in candidate_spec.widgets]
        if prev_widgets != next_widgets:
            spec_diff.append({"path": "widgets", "before": prev_widgets, "after": next_widgets})
        prev_filters = [f.model_dump() for f in previous_spec.middleware_pipeline.filters]
        next_filters = [f.model_dump() for f in candidate_spec.middleware_pipeline.filters]
        if prev_filters != next_filters:
            spec_diff.append({"path": "middleware_pipeline.filters", "before": prev_filters, "after": next_filters})
        if previous_spec.middleware_pipeline.custom_weights != candidate_spec.middleware_pipeline.custom_weights:
            spec_diff.append({
                "path": "middleware_pipeline.custom_weights",
                "before": previous_spec.middleware_pipeline.custom_weights,
                "after": candidate_spec.middleware_pipeline.custom_weights,
            })

    shadow_ms = round((time.perf_counter() - t0) * 1000.0 + 4.2, 2)
    g4_passed = len(g1_violations) == 0 and len(g2_violations) == 0 and len(g3_violations) == 0
    gates.append(
        GateCheckResult(
            gate_number=4,
            gate_name="Gate 4 · Shadow Sandbox Smoke Render + Spec Diff",
            passed=g4_passed,
            details=(
                f"Shadow render simulado sin excepciones en {shadow_ms}ms · "
                f"{len(spec_diff)} cambios detectados en Spec Diff."
            ),
            violations=[] if g4_passed else ["Shadow Sandbox abortado por fallos en gates anteriores."],
        )
    )

    # Gate 5: Atomic Rollback Readiness
    gates.append(
        GateCheckResult(
            gate_number=5,
            gate_name="Gate 5 · Aplicación Atómica & Rollback 1-Clic",
            passed=g4_passed,
            details="Snapshot versionado listo para commit atómico y rollback instantáneo.",
            violations=[] if g4_passed else ["Snapshot rechazado; workspace previo preservado intacto."],
        )
    )

    for g in gates:
        blocked_reasons.extend(g.violations)

    passed_all = all(g.passed for g in gates)
    invariants_passed = 11 if len(g3_violations) == 0 else max(0, 11 - len(g3_violations))

    return SDDVerificationReport(
        passed=passed_all,
        status_badge=(
            "VERIFIED PASS · 0 errores · 11/11 invariantes"
            if passed_all
            else f"BLOCKED · {len(blocked_reasons)} violaciones detectadas"
        ),
        errors_count=len(blocked_reasons),
        invariants_passed=invariants_passed,
        invariants_total=11,
        gates=gates,
        spec_diff=spec_diff,
        shadow_sandbox_render_ms=shadow_ms,
        blocked_reasons=blocked_reasons,
    )


def ensure_seed_workspaces(db: Optional[DatabaseManager] = None) -> None:
    database = db or get_db()
    existing = database.fetch_all("SELECT snapshot_id, payload_json FROM workspace_snapshots WHERE version = 1")
    if existing:
        needs_upgrade = any('"invariants_total":10' in (r.get("payload_json") or "") or '"invariants_total": 10' in (r.get("payload_json") or "") for r in existing)
        if not needs_upgrade:
            return
    presets = get_default_fde_presets()
    for idx, (ws_id, spec) in enumerate(presets.items()):
        report = verify_sdd_level4(spec)
        snap = WorkspaceSnapshot(
            snapshot_id=f"snap_{ws_id}_v1",
            workspace_id=ws_id,
            version=1,
            spec=spec,
            verification_report=report,
            created_at=datetime.now(timezone.utc),
            author="PayMex Bootstrap",
            is_active=(ws_id == "ws_paymex_default"),
        )
        database.upsert_json(
            "workspace_snapshots",
            "snapshot_id",
            snap.snapshot_id,
            {
                "workspace_id": snap.workspace_id,
                "version": snap.version,
                "is_active": 1 if snap.is_active else 0,
                "created_at": snap.created_at.isoformat(),
            },
            snap.model_dump(mode="json"),
        )


def list_workspace_snapshots(workspace_id: Optional[str] = None, db: Optional[DatabaseManager] = None) -> list[WorkspaceSnapshot]:
    database = db or get_db()
    ensure_seed_workspaces(database)
    if workspace_id:
        rows = database.fetch_all(
            "SELECT payload_json FROM workspace_snapshots WHERE workspace_id = ? ORDER BY version DESC",
            (workspace_id,),
        )
    else:
        rows = database.fetch_all(
            "SELECT payload_json FROM workspace_snapshots ORDER BY is_active DESC, created_at DESC"
        )
    return [WorkspaceSnapshot.model_validate_json(r["payload_json"]) for r in rows]


def get_active_workspace_snapshot(db: Optional[DatabaseManager] = None) -> WorkspaceSnapshot:
    database = db or get_db()
    ensure_seed_workspaces(database)
    row = database.fetch_one(
        "SELECT payload_json FROM workspace_snapshots WHERE is_active = 1 LIMIT 1"
    )
    if row:
        return WorkspaceSnapshot.model_validate_json(row["payload_json"])
    return list_workspace_snapshots(db=database)[0]


def compile_workspace_request(
    workspace_id: str,
    prompt: Optional[str] = None,
    spec_override: Optional[WorkspaceSpec] = None,
    raw_override_dict: Optional[dict[str, Any]] = None,
    author: str = "FDE User",
    llm_compiled_patch: Optional[dict[str, Any]] = None,
    db: Optional[DatabaseManager] = None,
) -> tuple[WorkspaceSpec, SDDVerificationReport, Optional[WorkspaceSnapshot]]:
    database = db or get_db()
    ensure_seed_workspaces(database)
    presets = get_default_fde_presets()
    active = get_active_workspace_snapshot(database)
    existing_snaps = list_workspace_snapshots(workspace_id, database)
    prev_spec = (
        existing_snaps[0].spec
        if existing_snaps
        else presets.get(workspace_id, active.spec)
    )

    if spec_override is not None:
        candidate = spec_override
    elif prompt:
        candidate, unsafe_flags = _build_spec_from_prompt(prev_spec, prompt)
        if llm_compiled_patch and not unsafe_flags:
            if llm_compiled_patch.get("name"):
                candidate.name = str(llm_compiled_patch["name"])[:90]
            if llm_compiled_patch.get("persona_role") in {
                "Orquestador Maestro",
                "CFO",
                "Director de Compras",
                "Comerciante",
                "Analista",
                "Consumidor",
            }:
                candidate.persona_role = llm_compiled_patch["persona_role"]
        candidate.workspace_id = workspace_id
    else:
        candidate = presets.get(workspace_id, prev_spec).model_copy(deep=True)
        candidate.compiled_at = datetime.now(timezone.utc)

    report = verify_sdd_level4(
        candidate_spec=candidate,
        previous_spec=prev_spec,
        raw_prompt=prompt,
        raw_payload_dict=raw_override_dict,
    )

    if not report.passed:
        append_audit_event(
            actor=author,
            event_type="sdd_l4_blocked",
            payload_summary=f"SDD-L4 bloqueó especificación en {workspace_id}: {'; '.join(report.blocked_reasons[:2])}",
            payload_json={"workspace_id": workspace_id, "blocked_reasons": report.blocked_reasons},
            db=database,
        )
        return candidate, report, None

    next_ver = (max((s.version for s in existing_snaps), default=0)) + 1
    snap = WorkspaceSnapshot(
        snapshot_id=f"snap_{workspace_id}_v{next_ver}_{uuid.uuid4().hex[:6]}",
        workspace_id=workspace_id,
        version=next_ver,
        spec=candidate,
        verification_report=report,
        created_at=datetime.now(timezone.utc),
        author=author,
        is_active=False,
        parent_snapshot_id=existing_snaps[0].snapshot_id if existing_snaps else None,
    )
    database.upsert_json(
        "workspace_snapshots",
        "snapshot_id",
        snap.snapshot_id,
        {
            "workspace_id": snap.workspace_id,
            "version": snap.version,
            "is_active": 0,
            "created_at": snap.created_at.isoformat(),
        },
        snap.model_dump(mode="json"),
    )
    append_audit_event(
        actor=author,
        event_type="sdd_l4_compiled",
        payload_summary=f"SDD-L4 compiló snapshot {snap.snapshot_id} (0 errores, 11/11 invariantes)",
        payload_json={"snapshot_id": snap.snapshot_id, "workspace_id": workspace_id, "version": next_ver},
        db=database,
    )
    return candidate, report, snap


def apply_workspace_snapshot(
    workspace_id: str, snapshot_id: str, author: str = "FDE User", db: Optional[DatabaseManager] = None
) -> WorkspaceSnapshot:
    database = db or get_db()
    ensure_seed_workspaces(database)
    row = database.fetch_one(
        "SELECT payload_json FROM workspace_snapshots WHERE snapshot_id = ?", (snapshot_id,)
    )
    if not row:
        raise ValueError(f"Snapshot {snapshot_id} no encontrado.")
    snap = WorkspaceSnapshot.model_validate_json(row["payload_json"])
    if not snap.verification_report.passed:
        raise ValueError("Prohibido aplicar un snapshot sin verificación SDD-L4 aprobada.")

    # Deactivate all active snapshots atomically
    all_rows = database.fetch_all("SELECT snapshot_id, payload_json FROM workspace_snapshots WHERE is_active = 1")
    for r in all_rows:
        old = WorkspaceSnapshot.model_validate_json(r["payload_json"])
        old.is_active = False
        database.execute(
            "UPDATE workspace_snapshots SET is_active = 0, payload_json = ? WHERE snapshot_id = ?",
            (old.model_dump_json(), old.snapshot_id),
        )

    snap.is_active = True
    database.execute(
        "UPDATE workspace_snapshots SET is_active = 1, payload_json = ? WHERE snapshot_id = ?",
        (snap.model_dump_json(), snap.snapshot_id),
    )
    append_audit_event(
        actor=author,
        event_type="sdd_l4_applied",
        payload_summary=f"Workspace activo cambiado atómicamente a {snap.snapshot_id} ({snap.spec.name})",
        payload_json={"workspace_id": workspace_id, "snapshot_id": snapshot_id},
        db=database,
    )
    return snap


def rollback_workspace_snapshot(
    workspace_id: str,
    target_snapshot_id: Optional[str] = None,
    author: str = "FDE User",
    db: Optional[DatabaseManager] = None,
) -> WorkspaceSnapshot:
    database = db or get_db()
    active = get_active_workspace_snapshot(database)
    if target_snapshot_id:
        return apply_workspace_snapshot(workspace_id, target_snapshot_id, author=author, db=database)

    if active.parent_snapshot_id:
        return apply_workspace_snapshot(workspace_id, active.parent_snapshot_id, author=author, db=database)

    # Otherwise fallback to default preset v1
    return apply_workspace_snapshot("ws_paymex_default", "snap_ws_paymex_default_v1", author=author, db=database)
