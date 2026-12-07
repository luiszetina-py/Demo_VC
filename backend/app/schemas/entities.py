"""Complete 32 Domain Entities + Epistemic Tags + Governance Contracts for Pay Mex."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class EpistemicLabel(str, Enum):
    HECHO_OBSERVADO = "HECHO OBSERVADO"
    ESTIMACION_DEL_MODELO = "ESTIMACIÓN DEL MODELO"
    INFERENCIA = "INFERENCIA"
    HIPOTESIS = "HIPÓTESIS"
    SIMULACION_DEMO = "SIMULACIÓN / DEMO"


class ConnectorStatus(str, Enum):
    CONECTADA = "CONECTADA"
    DEMO = "DEMO"
    SIMULACION = "SIMULACIÓN"
    EN_DESARROLLO = "EN DESARROLLO"
    PENDIENTE = "PENDIENTE"
    REQUIERE_INTEGRACION = "REQUIERE INTEGRACIÓN"
    ERROR = "ERROR"


class CommentCategory(str, Enum):
    INTENCION = "intencion"
    PRECIO = "precio"
    DISPONIBILIDAD = "disponibilidad"
    CALIDAD = "calidad"
    ALTERNATIVAS = "alternativas"
    RECOMENDACION = "recomendacion"
    INSATISFACCION = "insatisfaccion"
    SPAM = "spam"


class Incoterm(str, Enum):
    EXW = "EXW"
    FOB = "FOB"
    CIF = "CIF"
    DDP = "DDP"


class SupplierVerificationStatus(str, Enum):
    PROVEEDOR_IDENTIFICADO = "proveedor identificado"
    VERIFICACION_PENDIENTE = "verificación pendiente"
    VERIFICACION_COMPLETA = "verificación completa"
    COTIZACION_PENDIENTE = "cotización pendiente"
    COTIZACION_CONFIRMADA = "cotización confirmada"
    MUESTRA_NO_SOLICITADA = "muestra no solicitada"
    MUESTRA_SOLICITADA = "muestra solicitada"
    MUESTRA_VALIDADA = "muestra validada"
    COSTO_ESTIMADO = "costo estimado"
    COSTO_CONFIRMADO = "costo confirmado"
    LOGISTICA_ESTIMADA = "logística estimada"
    LOGISTICA_COTIZADA = "logística cotizada"


class PolicyAction(str, Enum):
    BUY_NOW = "BUY NOW"
    WAIT = "WAIT"
    NEGOTIATE = "NEGOTIATE"
    CHANGE_SUPPLIER = "CHANGE SUPPLIER"
    CHANGE_QUANTITY = "CHANGE QUANTITY"
    DO_NOT_BUY = "DO NOT BUY"


class AgentNodeStatus(str, Enum):
    IDLE = "idle"
    ANALYZING = "analyzing"
    DELEGATING = "delegating"
    VERIFYING = "verifying"
    CRITIQUING = "critiquing"
    WAITING_HITL = "waiting_hitl"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    ERROR = "error"


class EdgeType(str, Enum):
    DATA = "datos"
    CONTROL = "control"
    VALIDATION = "validacion"
    DEPENDENCY = "dependencia"
    DELEGATION = "delegacion"


class ProvenanceMeta(BaseModel):
    epistemic_label: EpistemicLabel
    source_name: str
    source_url_or_ref: str = ""
    observed_at: datetime
    confidence: float = Field(ge=0.0, le=1.0)
    formula_or_method: str = ""
    is_demo: bool = True
    demo_banner: str = "DEMO - DATOS SIMULADOS"


# --- 1..5: Señales Sociales, Creadores y Comentarios ---
class TrendSignal(BaseModel):
    id: str
    product_id: str
    platform: str
    state_code: str
    state_name: str
    city: Optional[str] = None
    signal_type: Literal[
        "promocion_observada",
        "intencion_inferida",
        "compra_reportada",
        "compra_confirmada",
    ]
    mentions_count: int = Field(ge=0)
    growth_pct_7d: float
    hashtags: list[str] = Field(default_factory=list)
    sampling_coverage_pct: float = Field(ge=0.0, le=100.0)
    sampling_bias_note: str
    provenance: ProvenanceMeta


class SocialPost(BaseModel):
    id: str
    creator_id: str
    platform: str
    product_id: str
    state_code: str
    caption_sanitized: str
    published_at: datetime
    views: int = Field(ge=0)
    likes: int = Field(ge=0)
    shares: int = Field(ge=0)
    comments_count: int = Field(ge=0)
    engagement_rate: float = Field(ge=0.0)
    is_sponsored: bool
    sponsored_disclosure: str
    provenance: ProvenanceMeta


class Creator(BaseModel):
    id: str
    handle: str
    display_name: str
    platform: str
    state_code: str
    state_name: str
    followers: int = Field(ge=0)
    engagement_rate: float = Field(ge=0.0)
    purchase_intent_comment_ratio: float = Field(ge=0.0, le=1.0)
    organic_vs_sponsored_ratio: float = Field(ge=0.0, le=1.0)
    creator_quality_score: float = Field(ge=0.0, le=100.0)
    authenticity_note: str  # Never makes unproven accusations
    ranking_criteria: dict[str, float] = Field(default_factory=dict)
    provenance: ProvenanceMeta


class Comment(BaseModel):
    id: str
    post_id: str
    product_id: str
    state_code: str
    text_sanitized: str
    created_at: datetime
    dedup_hash: str
    is_duplicate: bool = False
    week_bucket: str
    provenance: ProvenanceMeta


class CommentIntent(BaseModel):
    id: str
    comment_id: str
    product_id: str
    category: CommentCategory
    confidence: float = Field(ge=0.0, le=1.0)
    extracted_price_mention_mxn: Optional[float] = None
    extracted_variant_cue: Optional[str] = None
    rationale: str
    provenance: ProvenanceMeta


# --- 6..12: Producto, Variantes, Scoring, Pronóstico, Hipótesis y Tesis ---
class Product(BaseModel):
    id: str
    sku_root: str
    name: str
    category: str
    hs_code_tentative: str
    description: str
    local_retail_price_mxn: float = Field(gt=0)
    target_currency: str = "MXN"
    is_ip_restricted: bool = False
    regulatory_flags: list[str] = Field(default_factory=list)
    ten_point_validation: dict[str, dict[str, Any]] = Field(default_factory=dict)
    provenance: ProvenanceMeta


class ProductVariant(BaseModel):
    id: str
    product_id: str
    sku: str
    size: str
    color: str
    material_spec: str
    weight_kg: float = Field(gt=0)
    volume_cbm: float = Field(gt=0)
    demand_share_pct: float = Field(ge=0.0, le=100.0)


class ProductEntityMatch(BaseModel):
    id: str
    product_id: str
    source_phrase: str
    canonical_name: str
    match_confidence: float = Field(ge=0.0, le=1.0)
    matched_variants: list[str] = Field(default_factory=list)
    provenance: ProvenanceMeta


class TrendScore(BaseModel):
    id: str
    product_id: str
    trend_momentum_score: float = Field(ge=0.0, le=100.0)
    product_opportunity_score: float = Field(ge=0.0, le=100.0)
    is_calibrated_probability: bool = False  # Always explicit heuristic disclosure
    calibration_disclosure: str = (
        "Score heurístico ponderado (0–100) normalizado contra baseline; "
        "no representa probabilidad calibrada ni certeza de venta."
    )
    momentum_breakdown: dict[str, float] = Field(default_factory=dict)
    opportunity_breakdown: dict[str, float] = Field(default_factory=dict)
    penalties_applied: list[str] = Field(default_factory=list)
    contradictions_detected: list[str] = Field(default_factory=list)
    insufficient_data_flags: list[str] = Field(default_factory=list)
    baseline_comparison_multiplier: float
    provenance: ProvenanceMeta


class ForecastHorizon(BaseModel):
    horizon_days: Literal[7, 14, 30]
    expected_units_low: int = Field(ge=0)
    expected_units_mid: int = Field(ge=0)
    expected_units_high: int = Field(ge=0)
    conditioned_note: str


class Forecast(BaseModel):
    id: str
    product_id: str
    horizons: list[ForecastHorizon]
    seasonality_factor: float
    saturation_risk: Literal["bajo", "medio", "alto"]
    epistemic_warning: str = (
        "Pronóstico condicionado (demanda emergente / señal alcista); "
        "prohibido interpretar como venta garantizada."
    )
    provenance: ProvenanceMeta


class Hypothesis(BaseModel):
    id: str
    product_id: str
    statement: str
    arguments_pro: list[str]
    arguments_contra: list[str]
    validation_criteria: list[str]
    invalidation_criteria: list[str]
    conclusion: str
    user_facing_summary: str  # Must follow literal template from Section 5.2
    provenance: ProvenanceMeta


class ThesisEvidence(BaseModel):
    id: str
    hypothesis_id: str
    product_id: str
    claim: str
    supporting_ids: list[str]
    contradicting_ids: list[str]
    freshness_hours: float = Field(ge=0.0)
    provenance: ProvenanceMeta


# --- 13..19: Proveedores Asiáticos, KYC, Cotización, Muestras, Landed Cost, Logística ---
class Supplier(BaseModel):
    id: str
    name: str
    country: str
    city: str
    is_fictional_demo: bool = True
    years_operating: int = Field(ge=0)
    main_capabilities: list[str]
    defect_rate_reported_pct: float = Field(ge=0.0, le=100.0)
    on_time_rate_pct: float = Field(ge=0.0, le=100.0)
    ip_compliance_clear: bool = True
    lifecycle_states: list[SupplierVerificationStatus] = Field(default_factory=list)
    provenance: ProvenanceMeta


class SupplierVerification(BaseModel):
    id: str
    supplier_id: str
    kyc_status: Literal["verificado", "pendiente", "rechazado"]
    beneficiary_account_verified: bool
    beneficiary_change_flagged: bool = False
    business_license_checked: bool
    factory_audit_available: bool
    missing_docs: list[str] = Field(default_factory=list)
    verified_at: Optional[datetime] = None
    provenance: ProvenanceMeta


class PriceTier(BaseModel):
    min_qty: int = Field(gt=0)
    max_qty: Optional[int] = None
    unit_price_usd: float = Field(gt=0)


class SupplierQuote(BaseModel):
    id: str
    supplier_id: str
    product_id: str
    variant_spec: str
    incoterm: Incoterm
    currency: str = "USD"
    moq: int = Field(gt=0)
    unit_price_usd: float = Field(gt=0)
    price_tiers: list[PriceTier] = Field(default_factory=list)
    production_lead_days_min: int = Field(gt=0)
    production_lead_days_max: int = Field(gt=0)
    quote_status: SupplierVerificationStatus
    valid_until: datetime
    inventory_confirmed: bool
    capacity_confirmed: bool
    normalized_fob_equivalent_usd: float = Field(gt=0)
    normalization_notes: str
    provenance: ProvenanceMeta


class ProductSample(BaseModel):
    id: str
    supplier_id: str
    product_id: str
    status: Literal["no_solicitada", "solicitada", "en_transito", "validada", "rechazada"]
    sample_cost_usd: float = Field(ge=0.0)
    inspection_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    notes: str
    provenance: ProvenanceMeta


class LandedCostEstimate(BaseModel):
    id: str
    product_id: str
    supplier_id: str
    quote_id: str
    quantity: int = Field(gt=0)
    incoterm_source: Incoterm
    fx_rate_usd_mxn: float = Field(gt=0)
    tax_engine_version: str = "MX-SAT-LIGIE-2026.1"
    # Mandatory 100% transparent breakdown (MXN totals & unit)
    merchandise_mxn: float
    samples_mxn: float
    inspection_mxn: float
    packaging_mxn: float
    international_freight_mxn: float
    insurance_mxn: float
    igi_tariff_mxn: float
    igi_rate_pct: float
    dta_mxn: float
    iva_mxn: float
    iva_rate_pct: float
    customs_broker_mxn: float
    warehousing_mxn: float
    last_mile_mxn: float
    platform_and_payment_fees_mxn: float
    fx_buffer_mxn: float
    contingency_mxn: float
    total_landed_cost_mxn: float
    unit_landed_cost_mxn: float
    estimated_retail_price_mxn: float
    gross_margin_mxn: float
    gross_margin_pct: float
    net_margin_mxn: float
    net_margin_pct: float
    is_cost_confirmed: bool
    unknown_critical_costs: list[str] = Field(default_factory=list)
    provenance: ProvenanceMeta


class LogisticsQuote(BaseModel):
    id: str
    supplier_id: str
    origin_port: str
    destination_hub: str
    mode: Literal["maritimo_lcl", "maritimo_fcl", "aereo_express", "aereo_consol"]
    quote_valid_until: datetime
    is_confirmed_quote: bool
    freight_usd: float = Field(gt=0)
    insurance_usd: float = Field(ge=0)
    prep_days: int = Field(ge=0)
    transit_days_min: int = Field(gt=0)
    transit_days_max: int = Field(gt=0)
    customs_days_min: int = Field(gt=0)
    customs_days_max: int = Field(gt=0)
    last_mile_days_min: int = Field(gt=0)
    last_mile_days_max: int = Field(gt=0)
    route_viable: bool
    provenance: ProvenanceMeta


class DeliveryEstimate(BaseModel):
    id: str
    product_id: str
    supplier_id: str
    logistics_quote_id: str
    total_days_min: int = Field(gt=0)
    total_days_max: int = Field(gt=0)
    under_30_days_eligible: bool
    promise_text: str
    confirmation_status: Literal["confirmado_elegible_lt30d", "por confirmar"]
    missing_evidence: list[str] = Field(default_factory=list)
    evidence_checklist: dict[str, bool] = Field(default_factory=dict)
    provenance: ProvenanceMeta


# --- 20..25: Tiendas, Ofertas, Órdenes, Pagos, Envíos ---
class StoreConnection(BaseModel):
    id: str
    platform: Literal["shopify", "magento_adobe_commerce", "woocommerce"]
    store_name: str
    store_domain: str
    connector_status: ConnectorStatus
    oauth_scopes: list[str] = Field(default_factory=list)
    synced_products_count: int = 0
    is_demo: bool = True
    provenance: ProvenanceMeta


class StoreProduct(BaseModel):
    id: str
    store_id: str
    product_id: str
    draft_title: str
    draft_description_sanitized: str
    suggested_price_mxn: float = Field(gt=0)
    status: Literal["borrador", "pendiente_aprobacion_humana", "aprobado_demo", "publicado"]
    requires_human_approval: bool = True
    approval_id: Optional[str] = None
    provenance: ProvenanceMeta


class CommercialOffer(BaseModel):
    id: str
    product_id: str
    target_audience: Literal["consumidor", "comerciante"]
    quantity: int = Field(gt=0)
    unit_price_mxn: float = Field(gt=0)
    total_price_mxn: float = Field(gt=0)
    delivery_estimate: DeliveryEstimate
    policy_action: PolicyAction
    status: Literal["borrador", "esperando_aprobacion_hitl", "aprobada", "rechazada"]
    requires_human_approval: bool = True
    disclaimer: str
    provenance: ProvenanceMeta


class Order(BaseModel):
    id: str
    offer_id: str
    product_id: str
    buyer_type: Literal["consumidor", "comerciante"]
    quantity: int = Field(gt=0)
    total_mxn: float = Field(gt=0)
    payment_method: Literal["spei_mxn", "tarjeta_regulada", "transferencia_bancaria"]
    status: Literal["borrador", "pendiente_hitl", "autorizada_demo", "en_ejecucion_demo"]
    provenance: ProvenanceMeta


class Payment(BaseModel):
    id: str
    order_id: str
    rail: Literal["spei_mxn", "tarjeta_regulada", "transferencia_bancaria"]
    uses_crypto: bool = False  # Always False under Invariant #1
    amount_mxn: float = Field(gt=0)
    status: Literal["no_ejecutado", "pendiente_aprobacion_humana", "autorizado_demo"]
    approval_id: Optional[str] = None
    provenance: ProvenanceMeta


class Shipment(BaseModel):
    id: str
    order_id: str
    logistics_quote_id: str
    current_stage: Literal[
        "cotizacion",
        "aprobacion",
        "pago",
        "preparacion",
        "salida",
        "transporte",
        "aduana",
        "ultima_milla",
        "entrega",
    ]
    milestones: list[dict[str, Any]] = Field(default_factory=list)
    tracking_status: ConnectorStatus = ConnectorStatus.DEMO
    provenance: ProvenanceMeta


# --- 26..32: Ejecuciones Agénticas, Evidencias, Gobernanza ML, HITL y Audit Ledger ---
class AgentRun(BaseModel):
    id: str
    objective: str
    product_id: Optional[str] = None
    status: Literal["running", "waiting_hitl", "completed", "failed", "degraded_rate_limit"]
    llm_provider: str = "groq"
    llm_model: str = "openai/gpt-oss-120b"
    started_at: datetime
    completed_at: Optional[datetime] = None
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    estimated_api_cost_usd: float = 0.0
    ephemeral_subagents_spawned: list[str] = Field(default_factory=list)
    hitl_thread_id: Optional[str] = None
    steps: list[dict[str, Any]] = Field(default_factory=list)


class AgentTask(BaseModel):
    id: str
    run_id: str
    agent_id: str
    agent_name: str
    role_type: Literal[
        "Planner",
        "DomainAgent",
        "EphemeralDeepSubagent",
        "Verifier",
        "Critic",
        "PolicyManager",
        "HumanApproval",
    ]
    status: AgentNodeStatus
    parent_agent_id: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    latency_ms: float = 0.0
    tokens_used: int = 0
    input_summary: str
    output_summary: str
    warnings: list[str] = Field(default_factory=list)


class AgentEvidence(BaseModel):
    id: str
    run_id: str
    agent_id: str
    claim: str
    epistemic_label: EpistemicLabel
    epistemic_status: str = "HECHO OBSERVADO"
    source_connector: str = "PAYMEX_INTERNAL"
    source_ref: str
    url: Optional[str] = None
    domain: Optional[str] = None
    title: Optional[str] = None
    snippet: Optional[str] = None
    published_date: str = "sin fecha declarada"
    retrieved_at: Optional[datetime] = None
    relevance_score: Optional[float] = None
    query_used: Optional[str] = None
    cache_hit: bool = False
    injection_detected: bool = False
    mode: Literal["demo", "live"] = "demo"
    verified_by_deterministic_check: bool
    created_at: datetime


class ModelVersion(BaseModel):
    id: str
    name: str
    role: Literal["champion", "challenger", "baseline"]
    version_tag: str
    created_at: datetime
    is_active_production: bool
    requires_human_promotion: bool = True
    weights_or_params: dict[str, Any] = Field(default_factory=dict)


class ModelEvaluation(BaseModel):
    id: str
    model_version_id: str
    dataset_split: str
    leakage_free_verified: bool = True
    precision: float
    recall: float
    f1: float
    pr_auc: float
    brier_score: float
    ece: float
    mae: float
    rmse: float
    transaction_efficiency_score: float
    drift_detected: bool
    drift_details: str
    compared_against_baselines: list[dict[str, Any]] = Field(default_factory=list)
    evaluated_at: datetime


class Approval(BaseModel):
    id: str
    action_type: Literal[
        "authorize_purchase",
        "authorize_payment",
        "publish_store_product",
        "beneficiary_change",
        "promote_challenger_model",
        "apply_sdd_workspace_policy",
    ]
    entity_ref: str
    title: str
    summary: str
    risk_level: Literal["bajo", "medio", "alto", "critico"]
    status: Literal["pending", "approved", "rejected"]
    requested_by_agent: str
    decided_by_human: Optional[str] = None
    decision_note: Optional[str] = None
    langgraph_thread_id: Optional[str] = None
    created_at: datetime
    decided_at: Optional[datetime] = None


class AuditEvent(BaseModel):
    id: str
    seq: int
    timestamp: datetime
    actor: str
    event_type: str
    payload_summary: str
    payload_json: dict[str, Any] = Field(default_factory=dict)
    prev_hash: str
    event_hash: str
