/* Strict TypeScript Domain Contracts matching Pay Mex 32+3 Entities */

export type EpistemicLabel =
  | 'HECHO OBSERVADO'
  | 'ESTIMACIÓN DEL MODELO'
  | 'INFERENCIA'
  | 'HIPÓTESIS'
  | 'SIMULACIÓN / DEMO';

export type AgentNodeStatus =
  | 'idle'
  | 'analyzing'
  | 'delegating'
  | 'verifying'
  | 'critiquing'
  | 'waiting_hitl'
  | 'completed'
  | 'blocked'
  | 'error';

export type EdgeType = 'datos' | 'control' | 'validacion' | 'dependencia' | 'delegacion';

export interface ProvenanceMeta {
  epistemic_label: EpistemicLabel;
  source_name: string;
  source_url_or_ref: string;
  observed_at: string;
  confidence: number;
  formula_or_method: string;
  is_demo: boolean;
  demo_banner: string;
}

export interface AgentNodeDef {
  id: string;
  name: string;
  layer: string;
  hemisphere: 'core' | 'left' | 'center' | 'right' | 'outer';
  role_type: string;
  purpose: string;
  inputs: string[];
  processes: string[];
  outputs: string[];
  permissions: string[];
  policy: string;
  upstream: string[];
  downstream: string[];
  pos: [number, number, number];
  status: AgentNodeStatus;
  current_task: string;
  avg_latency_ms: number;
  model_binding: string;
}

export interface AgentEdgeDef {
  id: string;
  source: string;
  target: string;
  type: EdgeType;
}

export interface EphemeralSubagentDef {
  id: string;
  name: string;
  parent: string;
  pos: [number, number, number];
  budget_tokens: number;
}

export interface ConnectorRecord {
  id: string;
  name: string;
  category: string;
  status: string;
  auth_type: string;
  tos_compliance: string;
  tested: boolean;
}

export interface TrendSignal {
  id: string;
  product_id: string;
  platform: string;
  state_code: string;
  state_name: string;
  city?: string | null;
  signal_type: 'promocion_observada' | 'intencion_inferida' | 'compra_reportada' | 'compra_confirmada';
  mentions_count: number;
  growth_pct_7d: number;
  hashtags: string[];
  sampling_coverage_pct: number;
  sampling_bias_note: string;
  provenance: ProvenanceMeta;
}

export interface Creator {
  id: string;
  handle: string;
  display_name: string;
  platform: string;
  state_code: string;
  state_name: string;
  followers: number;
  engagement_rate: number;
  purchase_intent_comment_ratio: number;
  organic_vs_sponsored_ratio: number;
  creator_quality_score: number;
  authenticity_note: string;
  ranking_criteria: Record<string, number>;
  provenance: ProvenanceMeta;
}

export interface CommentRecord {
  id: string;
  post_id: string;
  product_id: string;
  state_code: string;
  text_sanitized: string;
  created_at: string;
  dedup_hash: string;
  is_duplicate: boolean;
  week_bucket: string;
  provenance: ProvenanceMeta;
}

export interface CommentIntentRecord {
  id: string;
  comment_id: string;
  product_id: string;
  category: string;
  confidence: number;
  extracted_price_mention_mxn?: number | null;
  extracted_variant_cue?: string | null;
  rationale: string;
}

export interface ProductVariant {
  id: string;
  product_id: string;
  sku: string;
  size: string;
  color: string;
  material_spec: string;
  weight_kg: number;
  volume_cbm: number;
  demand_share_pct: number;
}

export interface ProductRecord {
  id: string;
  sku_root: string;
  name: string;
  category: string;
  hs_code_tentative: string;
  description: string;
  local_retail_price_mxn: number;
  target_currency: string;
  is_ip_restricted: boolean;
  regulatory_flags: string[];
  ten_point_validation: Record<string, { status: string; detail: string }>;
  provenance: ProvenanceMeta;
}

export interface TrendScore {
  id: string;
  product_id: string;
  trend_momentum_score: number;
  product_opportunity_score: number;
  is_calibrated_probability: boolean;
  calibration_disclosure: string;
  momentum_breakdown: Record<string, number>;
  opportunity_breakdown: Record<string, number>;
  penalties_applied: string[];
  contradictions_detected: string[];
  insufficient_data_flags: string[];
  baseline_comparison_multiplier: number;
  provenance: ProvenanceMeta;
}

export interface ForecastRecord {
  id: string;
  product_id: string;
  horizons: Array<{
    horizon_days: 7 | 14 | 30;
    expected_units_low: number;
    expected_units_mid: number;
    expected_units_high: number;
    conditioned_note: string;
  }>;
  seasonality_factor: number;
  saturation_risk: string;
  epistemic_warning: string;
  provenance: ProvenanceMeta;
}

export interface HypothesisRecord {
  id: string;
  product_id: string;
  statement: string;
  arguments_pro: string[];
  arguments_contra: string[];
  validation_criteria: string[];
  invalidation_criteria: string[];
  conclusion: string;
  user_facing_summary: string;
  provenance: ProvenanceMeta;
}

export interface SupplierRecord {
  id: string;
  name: string;
  country: string;
  city: string;
  is_fictional_demo: boolean;
  years_operating: number;
  main_capabilities: string[];
  defect_rate_reported_pct: number;
  on_time_rate_pct: number;
  ip_compliance_clear: boolean;
  lifecycle_states: string[];
}

export interface SupplierVerification {
  id: string;
  supplier_id: string;
  kyc_status: 'verificado' | 'pendiente' | 'rechazado';
  beneficiary_account_verified: boolean;
  beneficiary_change_flagged: boolean;
  business_license_checked: boolean;
  factory_audit_available: boolean;
  missing_docs: string[];
}

export interface SupplierQuote {
  id: string;
  supplier_id: string;
  product_id: string;
  variant_spec: string;
  incoterm: 'EXW' | 'FOB' | 'CIF' | 'DDP';
  currency: string;
  moq: number;
  unit_price_usd: number;
  price_tiers: Array<{ min_qty: number; max_qty?: number | null; unit_price_usd: number }>;
  production_lead_days_min: number;
  production_lead_days_max: number;
  quote_status: string;
  valid_until: string;
  inventory_confirmed: boolean;
  capacity_confirmed: boolean;
  normalized_fob_equivalent_usd: number;
  normalization_notes: string;
}

export interface LandedCostEstimate {
  id: string;
  product_id: string;
  supplier_id: string;
  quote_id: string;
  quantity: number;
  incoterm_source: string;
  fx_rate_usd_mxn: number;
  tax_engine_version: string;
  merchandise_mxn: number;
  samples_mxn: number;
  inspection_mxn: number;
  packaging_mxn: number;
  international_freight_mxn: number;
  insurance_mxn: number;
  igi_tariff_mxn: number;
  igi_rate_pct: number;
  dta_mxn: number;
  iva_mxn: number;
  iva_rate_pct: number;
  customs_broker_mxn: number;
  warehousing_mxn: number;
  last_mile_mxn: number;
  platform_and_payment_fees_mxn: number;
  fx_buffer_mxn: number;
  contingency_mxn: number;
  total_landed_cost_mxn: number;
  unit_landed_cost_mxn: number;
  estimated_retail_price_mxn: number;
  gross_margin_mxn: number;
  gross_margin_pct: number;
  net_margin_mxn: number;
  net_margin_pct: number;
  is_cost_confirmed: boolean;
  unknown_critical_costs: string[];
  provenance: ProvenanceMeta;
}

export interface DeliveryEstimate {
  id: string;
  product_id: string;
  supplier_id: string;
  logistics_quote_id: string;
  total_days_min: number;
  total_days_max: number;
  under_30_days_eligible: boolean;
  promise_text: string;
  confirmation_status: 'confirmado_elegible_lt30d' | 'por confirmar';
  missing_evidence: string[];
  evidence_checklist: Record<string, boolean>;
}

export interface ParetoPoint {
  id: string;
  label: string;
  supplier_id: string;
  logistics_mode: string;
  incoterm: string;
  quantity: number;
  unit_landed_cost_mxn: number;
  total_days_max: number;
  risk_score: number;
  net_margin_pct: number;
  objective_value: number;
  is_pareto_optimal: boolean;
  under_30_days_eligible: boolean;
}

export interface MonteCarloSummary {
  trials: number;
  p10_unit_landed_mxn: number;
  p50_unit_landed_mxn: number;
  p90_unit_landed_mxn: number;
  p10_net_margin_pct: number;
  p50_net_margin_pct: number;
  p90_net_margin_pct: number;
  prob_under_30_days: number;
  prob_positive_margin: number;
  histogram_bins: Array<{ range_label: string; midpoint: number; count: number }>;
}

export interface PolicyRecommendation {
  action: 'BUY NOW' | 'WAIT' | 'NEGOTIATE' | 'CHANGE SUPPLIER' | 'CHANGE QUANTITY' | 'DO NOT BUY';
  primary_reason: string;
  best_alternative: string;
  expected_total_cost_mxn: number;
  expected_margin_pct_low: number;
  expected_margin_pct_mid: number;
  expected_margin_pct_high: number;
  key_risks: string[];
  quote_valid_until: string;
  confidence: number;
  missing_data: string[];
  change_conditions: string[];
  hard_blocks_triggered: string[];
}

export interface ApprovalRecord {
  id: string;
  action_type: string;
  entity_ref: string;
  title: string;
  summary: string;
  risk_level: string;
  status: 'pending' | 'approved' | 'rejected';
  requested_by_agent: string;
  decided_by_human?: string | null;
  decision_note?: string | null;
  langgraph_thread_id?: string | null;
  created_at: string;
  decided_at?: string | null;
}

export interface StoreConnection {
  id: string;
  platform: 'shopify' | 'magento_adobe_commerce' | 'woocommerce';
  store_name: string;
  store_domain: string;
  connector_status: string;
  oauth_scopes: string[];
  synced_products_count: number;
  is_demo: boolean;
}

export interface StoreProduct {
  id: string;
  store_id: string;
  product_id: string;
  draft_title: string;
  draft_description_sanitized: string;
  suggested_price_mxn: number;
  status: string;
  requires_human_approval: boolean;
  approval_id?: string | null;
}

export interface AuditEventRecord {
  id: string;
  seq: number;
  timestamp: string;
  actor: string;
  event_type: string;
  payload_summary: string;
  payload_json: Record<string, unknown>;
  prev_hash: string;
  event_hash: string;
}

export type PrimitiveId =
  | 'NeuralBrain3DViewport'
  | 'MexicoGeoRadarMap'
  | 'ParetoFrontierChart'
  | 'LandedCostBreakdownMatrix'
  | 'WhatIfStressSimulator'
  | 'BuyWaitNegotiateDecisionCard'
  | 'InfluencerCommerceGraphPanel'
  | 'CommentTaxonomyAnalyzer'
  | 'HypothesisThesisBrief'
  | 'SupplierComparisonGrid'
  | 'AgentDAGTelemetryStream'
  | 'HITLApprovalQueue'
  | 'MerchantStoreSyncDesk'
  | 'MobileConsumerTimeline'
  | 'TavilyLiveEvidenceFeed';

export interface LiveEvidenceItem {
  id: string;
  run_id: string;
  agent_id: string;
  claim: string;
  epistemic_label: EpistemicLabel;
  epistemic_status: string;
  source_connector: string;
  source_ref: string;
  url?: string | null;
  domain?: string | null;
  title?: string | null;
  snippet?: string | null;
  published_date: string;
  retrieved_at?: string | null;
  relevance_score?: number | null;
  query_used?: string | null;
  cache_hit: boolean;
  injection_detected: boolean;
  mode: 'demo' | 'live';
}

export interface LiveSupplierCandidate {
  domain: string;
  title: string;
  url: string;
  published_date: string;
  snippet: string;
  kyc_status: string;
  incoterm_status: string;
  epistemic_status: string;
  source_connector: string;
}

export interface LiveDossier {
  mode: 'live';
  query: string;
  evidences: LiveEvidenceItem[];
  suppliers_discovered: LiveSupplierCandidate[];
  landed_cost: LandedCostEstimate;
  delivery_estimate: DeliveryEstimate;
  policy_recommendation: PolicyRecommendation;
  assumptions: {
    fob_unit_usd_est: number;
    retail_price_mxn_est: number;
    igi_rate_pct_est: number;
    fx_rate_usd_mxn: number;
    fx_source: string;
    quantity: number;
    tariff_status: string;
    ventas_status: string;
  };
  ventas_status: string;
  tariff_status: string;
  delivery_status: string;
  tavily_calls_used: number;
  max_calls_per_run: number;
}

export interface MiddlewareFilterRule {
  field: string;
  operator: 'eq' | 'neq' | 'gte' | 'lte' | 'in' | 'contains';
  value: unknown;
}

export interface WorkspaceSpec {
  schema_version: string;
  workspace_id: string;
  name: string;
  persona_role: string;
  description: string;
  layout_columns_desktop: 12;
  widgets: Array<{
    instance_id: string;
    primitive_id: PrimitiveId;
    title: string;
    col_span_desktop: number;
    col_span_tablet: number;
    col_span_mobile: number;
    row_order: number;
    props: Record<string, unknown>;
  }>;
  middleware_pipeline: {
    id: string;
    name: string;
    ast_depth: number;
    filters: MiddlewareFilterRule[];
    sort_by: string;
    sort_dir: 'asc' | 'desc';
    custom_weights?: Record<string, number> | null;
    custom_weights_label: string;
    derived_kpis: Array<{
      id: string;
      label: string;
      formula_type: string;
      params: Record<string, number>;
      epistemic_tag: string;
    }>;
    alert_rules: Array<{
      id: string;
      name: string;
      condition_field: string;
      operator: string;
      threshold: number;
      severity: string;
    }>;
  };
  scoped_theme_tokens: {
    surface_bg: string;
    panel_bg: string;
    accent_primary: string;
    accent_secondary: string;
    contrast_ratio_verified: number;
    density: string;
  };
  epistemic_locks: Record<string, boolean>;
  compiled_at: string;
  compiled_by: string;
}

export interface SDDVerificationReport {
  passed: boolean;
  status_badge: string;
  errors_count: number;
  invariants_passed: number;
  invariants_total: number;
  gates: Array<{
    gate_number: number;
    gate_name: string;
    passed: boolean;
    details: string;
    violations: string[];
  }>;
  spec_diff: Array<{ path: string; before: unknown; after: unknown }>;
  shadow_sandbox_render_ms: number;
  blocked_reasons: string[];
}

export interface WorkspaceSnapshot {
  snapshot_id: string;
  workspace_id: string;
  version: number;
  spec: WorkspaceSpec;
  verification_report: SDDVerificationReport;
  created_at: string;
  author: string;
  is_active: boolean;
  parent_snapshot_id?: string | null;
}

export interface LLMHealth {
  provider: string;
  model: string;
  status: string;
  model_verified: boolean;
  latency_ms: number;
  detail: string;
  checked_at: string;
}

export interface TavilyHealth {
  connector: string;
  status: string;
  latency_ms: number;
  calls_total: number;
  cache_hits: number;
  detail: string;
  checked_at: string;
}

export interface ConnectorsHealthResponse {
  checked_at: string;
  groq: LLMHealth;
  tavily: TavilyHealth;
  connectors: ConnectorRecord[];
}

export interface SwarmRunRecord {
  id: string;
  thread_id?: string;
  mode?: 'demo' | 'live';
  live_query?: string;
  objective: string;
  status: string;
  total_latency_ms: number;
  total_tokens: number;
  started_at: string;
  ephemeral_subagents_spawned?: string[];
  steps: Array<Record<string, unknown>>;
  telemetry_events?: Array<Record<string, unknown>>;
  final_report?: {
    run_id?: string;
    mode?: 'demo' | 'live';
    live_query?: string;
    epistemic_label?: string;
    insight?: {
      executive_summary: string;
      key_contradiction: string;
      recommended_next_step: string;
    };
    critic_findings?: string[];
    live_dossier?: LiveDossier;
    [k: string]: unknown;
  };
}

export interface OverviewPayload {
  platform: {
    name: string;
    slogan: string;
    promise: string;
    demo_banner: string;
    llm_provider: string;
    llm_model: string;
    invariants: Record<string, boolean>;
    tavily?: {
      connector: string;
      status: string;
      configured: boolean;
      max_calls_per_run: number;
      cache_ttl_seconds: number;
      calls_total: number;
      cache_hits: number;
    };
  };
  agents: AgentNodeDef[];
  edges: AgentEdgeDef[];
  ephemeral_subagent_templates: EphemeralSubagentDef[];
  connectors: ConnectorRecord[];
  demo_dataset: {
    demo_banner: string;
    product: ProductRecord;
    variants: ProductVariant[];
    geo_signals: TrendSignal[];
    creators: Creator[];
    posts: Array<Record<string, unknown>>;
    comments: CommentRecord[];
    comment_intents: CommentIntentRecord[];
    comment_summary: {
      total_raw_comments: number;
      unique_comments: number;
      duplicates_removed: number;
      category_counts: Record<string, number>;
      category_ratios_pct: Record<string, number>;
      weekly_ratios: Array<Record<string, unknown>>;
      avg_price_willingness_mxn: number | null;
    };
    suppliers: SupplierRecord[];
    verifications: Record<string, SupplierVerification>;
    quotes: SupplierQuote[];
    samples: Array<{
      id: string;
      supplier_id: string;
      status: string;
      sample_cost_usd: number;
      inspection_score: number | null;
      notes: string;
    }>;
    logistics_quotes: Array<{
      id: string;
      supplier_id: string;
      origin_port: string;
      destination_hub: string;
      mode: string;
      is_confirmed_quote: boolean;
      freight_usd: number;
      route_viable: boolean;
    }>;
    landed_cost_air: LandedCostEstimate;
    landed_cost_sea: LandedCostEstimate;
    delivery_air: DeliveryEstimate;
    delivery_sea: DeliveryEstimate;
    trend_score: TrendScore;
    forecast: ForecastRecord;
    hypothesis: HypothesisRecord;
    pareto_points: ParetoPoint[];
    monte_carlo_air: MonteCarloSummary;
    policy_air: PolicyRecommendation;
    policy_sea: PolicyRecommendation;
    policy_hk_blocked: PolicyRecommendation;
    shipment: {
      id: string;
      current_stage: string;
      milestones: Array<{ stage: string; label: string; status: string; note: string }>;
    };
    revenue_lines: Array<{ id: string; name: string; basis: string; status: string }>;
  };
  approvals: ApprovalRecord[];
  stores: StoreConnection[];
  store_products: StoreProduct[];
  offers: Array<Record<string, unknown>>;
  recent_runs: SwarmRunRecord[];
  model_governance: {
    evaluation: {
      id: string;
      dataset_split: string;
      leakage_free_verified: boolean;
      precision: number;
      recall: number;
      f1: number;
      pr_auc: number;
      brier_score: number;
      ece: number;
      mae: number;
      rmse: number;
      transaction_efficiency_score: number;
      drift_detected: boolean;
      drift_details: string;
    };
    champion_metrics: Record<string, number | string>;
    challenger_metrics: Record<string, number | string>;
    baselines: Array<Record<string, number | string>>;
    governance_11_steps: Array<{ step: number; name: string; status: string }>;
  };
  active_workspace: WorkspaceSnapshot;
  audit_chain_status: { valid: boolean; checked_events: number; head_hash?: string };
}
