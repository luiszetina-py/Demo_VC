"""API Request/Response schemas matching all mandatory REST + SSE contracts."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.entities import Incoterm, PolicyAction
from app.schemas.sdd import SDDVerificationReport, WorkspaceSnapshot, WorkspaceSpec


class TrendScanRequest(BaseModel):
    query: str = "Chaqueta Geo 2026"
    mode: Literal["demo", "live"] = "demo"
    quantity: int = Field(default=300, ge=1, le=50000)
    states: list[str] = Field(default_factory=list)
    use_llm_enrichment: bool = True
    tenant_id: str = "paymex-demo-tenant"


class SourceProductRequest(BaseModel):
    quantity: int = Field(default=300, ge=1, le=100000)
    target_days_max: int = Field(default=30, ge=5, le=120)
    use_llm_deep_subagents: bool = True
    supplier_ids: list[str] = Field(default_factory=list)


class WhatIfSimulationRequest(BaseModel):
    supplier_id: str = "sup_vertex_shenzhen_demo"
    quote_id: str = "quote_vertex_fob_300"
    quantity: int = Field(default=300, ge=20, le=50000)
    fx_rate_usd_mxn: float = Field(default=19.85, ge=12.0, le=35.0)
    igi_rate_pct: float = Field(default=15.0, ge=0.0, le=50.0)
    freight_multiplier: float = Field(default=1.0, ge=0.5, le=3.0)
    retail_price_mxn: float = Field(default=1190.0, ge=100.0, le=50000.0)
    logistics_mode: Literal["aereo_consol", "maritimo_lcl", "aereo_express"] = "aereo_consol"
    inventory_confirmed: bool = True
    logistics_quote_confirmed: bool = True
    kyc_verified: bool = True
    beneficiary_changed_unverified: bool = False
    monte_carlo_trials: int = Field(default=500, ge=100, le=2000)


class CreateOfferRequest(BaseModel):
    product_id: str = "prod_chaqueta_geo_2026"
    target_audience: Literal["consumidor", "comerciante"] = "comerciante"
    quantity: int = Field(default=300, ge=1, le=50000)
    supplier_id: str = "sup_vertex_shenzhen_demo"
    logistics_mode: Literal["aereo_consol", "maritimo_lcl", "aereo_express"] = "aereo_consol"
    unit_offer_price_mxn: float = Field(default=1190.0, gt=0)


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    decided_by_human: str = Field(min_length=2, max_length=120)
    decision_note: str = Field(default="Revisado y autorizado bajo protocolo HITL Pay Mex.")


class ConnectStoreRequest(BaseModel):
    platform: Literal["shopify", "magento_adobe_commerce", "woocommerce"]
    store_name: str = Field(min_length=2, max_length=120)
    store_domain: str = Field(min_length=4, max_length=160)
    mode: Literal["demo", "oauth_pending"] = "demo"


class StoreRecommendationsRequest(BaseModel):
    product_id: str = "prod_chaqueta_geo_2026"
    suggested_price_mxn: float = Field(default=1190.0, gt=0)
    request_publish_approval: bool = True


class ModelEvaluateRequest(BaseModel):
    candidate_version_id: str = "model_challenger_marl_v2_4"
    dataset_split: str = "mx_temporal_holdout_2026_q4"
    promote_if_better: bool = False


class SDDCompileRequest(BaseModel):
    workspace_id: str = "ws_paymex_default"
    prompt: Optional[str] = None
    spec_override: Optional[WorkspaceSpec] = None
    use_llm: bool = True
    author: str = "FDE User"


class SDDApplyRequest(BaseModel):
    snapshot_id: str
    author: str = "FDE User"


class SDDRollbackRequest(BaseModel):
    target_snapshot_id: Optional[str] = None
    author: str = "FDE User"


class LLMHealthResponse(BaseModel):
    provider: str = "groq"
    model: str = "openai/gpt-oss-120b"
    status: Literal["CONECTADA", "DEGRADADO / RATE LIMITED", "ERROR"]
    model_verified: bool
    latency_ms: float
    detail: str
    checked_at: str


class ParetoPoint(BaseModel):
    id: str
    label: str
    supplier_id: str
    logistics_mode: str
    incoterm: Incoterm
    quantity: int
    unit_landed_cost_mxn: float
    total_days_max: int
    risk_score: float
    net_margin_pct: float
    objective_value: float
    is_pareto_optimal: bool
    under_30_days_eligible: bool


class MonteCarloSummary(BaseModel):
    trials: int
    p10_unit_landed_mxn: float
    p50_unit_landed_mxn: float
    p90_unit_landed_mxn: float
    p10_net_margin_pct: float
    p50_net_margin_pct: float
    p90_net_margin_pct: float
    prob_under_30_days: float
    prob_positive_margin: float
    histogram_bins: list[dict[str, Any]]


class PolicyRecommendation(BaseModel):
    action: PolicyAction
    primary_reason: str
    best_alternative: str
    expected_total_cost_mxn: float
    expected_margin_pct_low: float
    expected_margin_pct_mid: float
    expected_margin_pct_high: float
    key_risks: list[str]
    quote_valid_until: str
    confidence: float
    missing_data: list[str]
    change_conditions: list[str]
    hard_blocks_triggered: list[str]
    epistemic_label: str = "ESTIMACIÓN DEL MODELO"


class SDDCompileResponse(BaseModel):
    compiled_spec: WorkspaceSpec
    verification_report: SDDVerificationReport
    candidate_snapshot: Optional[WorkspaceSnapshot] = None
