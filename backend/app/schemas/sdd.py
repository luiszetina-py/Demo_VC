"""SDD Level 4 Entities (WorkspaceSpec, WorkspaceSnapshot, MiddlewarePipelineSpec) + AST."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


PrimitiveId = Literal[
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
]


class MiddlewareFilterRule(BaseModel):
    field: Literal[
        "state_code",
        "category",
        "opportunity_score",
        "trend_momentum_score",
        "net_margin_pct",
        "moq",
        "under_30_days_eligible",
        "policy_action",
        "epistemic_label",
        "mode",
        "domain",
    ]
    operator: Literal["eq", "neq", "gte", "lte", "in", "contains"]
    value: Any


class DerivedKPIDefinition(BaseModel):
    id: str
    label: str
    formula_type: Literal[
        "weighted_opportunity",
        "margin_minus_risk",
        "avg_landed_cost",
        "count_matching",
        "fx_sensitivity_delta",
    ]
    params: dict[str, float] = Field(default_factory=dict)
    epistemic_tag: Literal["PESOS DE VISTA PERSONALIZADA", "ESTIMACIÓN DEL MODELO"] = (
        "PESOS DE VISTA PERSONALIZADA"
    )


class AlertRuleAST(BaseModel):
    id: str
    name: str
    condition_field: Literal[
        "net_margin_pct",
        "opportunity_score",
        "fx_rate_usd_mxn",
        "total_days_max",
    ]
    operator: Literal["lt", "gt", "lte", "gte"]
    threshold: float
    severity: Literal["info", "warning", "critical"]


class MiddlewarePipelineSpec(BaseModel):
    """Entidad SDD-L4 #3: Declarative Query & Transform AST (max depth bounded)."""

    id: str
    name: str
    ast_depth: int = Field(ge=1, le=4)
    filters: list[MiddlewareFilterRule] = Field(default_factory=list)
    sort_by: Literal[
        "opportunity_score",
        "trend_momentum_score",
        "net_margin_pct",
        "unit_landed_cost_mxn",
        "total_days_min",
    ] = "opportunity_score"
    sort_dir: Literal["asc", "desc"] = "desc"
    custom_weights: Optional[dict[str, float]] = None
    custom_weights_label: str = "PESOS DE VISTA PERSONALIZADA"
    derived_kpis: list[DerivedKPIDefinition] = Field(default_factory=list)
    alert_rules: list[AlertRuleAST] = Field(default_factory=list)


class WidgetBinding(BaseModel):
    instance_id: str
    primitive_id: PrimitiveId
    title: str
    col_span_desktop: int = Field(ge=1, le=12)
    col_span_tablet: int = Field(ge=1, le=12, default=12)
    col_span_mobile: int = Field(ge=1, le=12, default=12)
    row_order: int = Field(ge=1, le=20)
    props: dict[str, Any] = Field(default_factory=dict)


class ScopedThemeTokens(BaseModel):
    surface_bg: str = "#04070F"
    panel_bg: str = "#080D1A"
    accent_primary: str = "#00D4FF"
    accent_secondary: str = "#38BDF8"
    contrast_ratio_verified: float = Field(ge=4.5, default=11.4)
    density: Literal["compact", "standard", "executive"] = "standard"


class EpistemicLocks(BaseModel):
    show_demo_watermark: Literal[True] = True
    show_epistemic_badges: Literal[True] = True
    enforce_under_30_days_gate: Literal[True] = True
    enforce_hitl_gates: Literal[True] = True
    show_full_landed_cost_matrix: Literal[True] = True
    forbid_sales_guarantees: Literal[True] = True
    preserve_live_vs_demo_distinction: Literal[True] = True
    preserve_source_urls_provenance: Literal[True] = True


class WorkspaceSpec(BaseModel):
    """Entidad SDD-L4 #1: Formal Executable Workspace Specification (.paymex.spec.json)."""

    schema_version: str = "4.0.0"
    workspace_id: str
    name: str
    persona_role: Literal[
        "Orquestador Maestro",
        "CFO",
        "Director de Compras",
        "Comerciante",
        "Analista",
        "Consumidor",
    ]
    description: str
    layout_columns_desktop: Literal[12] = 12
    widgets: list[WidgetBinding] = Field(min_length=1, max_length=10)
    middleware_pipeline: MiddlewarePipelineSpec
    scoped_theme_tokens: ScopedThemeTokens = Field(default_factory=ScopedThemeTokens)
    epistemic_locks: EpistemicLocks = Field(default_factory=EpistemicLocks)
    compiled_at: datetime
    compiled_by: str = "SDD-L4 Workspace Compiler"


class GateCheckResult(BaseModel):
    gate_number: int
    gate_name: str
    passed: bool
    details: str
    violations: list[str] = Field(default_factory=list)


class SDDVerificationReport(BaseModel):
    passed: bool
    status_badge: str
    errors_count: int
    invariants_passed: int
    invariants_total: int = 11
    gates: list[GateCheckResult]
    spec_diff: list[dict[str, Any]] = Field(default_factory=list)
    shadow_sandbox_render_ms: float = 0.0
    blocked_reasons: list[str] = Field(default_factory=list)


class WorkspaceSnapshot(BaseModel):
    """Entidad SDD-L4 #2: Versioned Atomic Workspace Snapshot supporting 1-click Rollback."""

    snapshot_id: str
    workspace_id: str
    version: int = Field(ge=1)
    spec: WorkspaceSpec
    verification_report: SDDVerificationReport
    created_at: datetime
    author: str
    is_active: bool = False
    parent_snapshot_id: Optional[str] = None
