/* Typed API client for Pay Mex FastAPI + SSE backend */

import type {
  ApprovalRecord,
  AuditEventRecord,
  ConnectorsHealthResponse,
  DeliveryEstimate,
  LandedCostEstimate,
  LLMHealth,
  MonteCarloSummary,
  OverviewPayload,
  ParetoPoint,
  PolicyRecommendation,
  SDDVerificationReport,
  StoreConnection,
  StoreProduct,
  SwarmRunRecord,
  WorkspaceSnapshot,
  WorkspaceSpec,
} from '../types/paymex';

const rawApiBase = (import.meta.env.VITE_API_BASE_URL ?? '').trim();
export const API_BASE_URL = rawApiBase.replace(/\/+$/, '');

export function buildApiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return `${API_BASE_URL}${normalized}`;
}

export function createApiEventSource(path: string): EventSource {
  return new EventSource(buildApiUrl(path));
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(buildApiUrl(url), {
    headers: {
      'Content-Type': 'application/json',
      'X-Tenant-ID': 'paymex-demo-tenant',
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!resp.ok) {
    const body = await resp.text().catch(() => '');
    throw new Error(`HTTP ${resp.status}: ${body || resp.statusText}`);
  }
  return (await resp.json()) as T;
}

export const paymexApi = {
  getOverview: () => requestJson<OverviewPayload>('/api/overview'),
  getLLMHealth: () => requestJson<LLMHealth>('/api/health/llm'),
  getConnectorsHealth: () => requestJson<ConnectorsHealthResponse>('/api/health/connectors'),
  scanTrends: (query: string, useLlm = true, mode: 'demo' | 'live' = 'demo', quantity = 300) =>
    requestJson<{
      run_id: string;
      mode: 'demo' | 'live';
      status: string;
      epistemic_banner: string;
      run: SwarmRunRecord;
    }>('/api/trends/scan', {
      method: 'POST',
      body: JSON.stringify({ query, use_llm_enrichment: useLlm, mode, quantity }),
    }),
  sourceProduct: (productId: string, quantity = 300, useLlm = true) =>
    requestJson<Record<string, unknown>>(`/api/products/${productId}/source`, {
      method: 'POST',
      body: JSON.stringify({ quantity, use_llm_deep_subagents: useLlm }),
    }),
  simulateWhatIf: (
    productId: string,
    payload: {
      supplier_id: string;
      quote_id: string;
      quantity: number;
      fx_rate_usd_mxn: number;
      igi_rate_pct: number;
      freight_multiplier: number;
      retail_price_mxn: number;
      logistics_mode: 'aereo_consol' | 'maritimo_lcl' | 'aereo_express';
      inventory_confirmed: boolean;
      logistics_quote_confirmed: boolean;
      kyc_verified: boolean;
      beneficiary_changed_unverified: boolean;
      monte_carlo_trials?: number;
    },
  ) =>
    requestJson<{
      landed_cost: LandedCostEstimate;
      delivery_estimate: DeliveryEstimate;
      monte_carlo: MonteCarloSummary;
      policy: PolicyRecommendation;
      pareto_frontier: ParetoPoint[];
    }>(`/api/products/${productId}/simulate-what-if`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getDossier: (productId: string) =>
    requestJson<{
      product: Record<string, unknown>;
      ten_point_validation: Record<string, { status: string; detail: string }>;
      rfq_es: string;
      rfq_en: string;
      generated_at: string;
    }>(`/api/products/${productId}/dossier`),
  createOffer: (payload: {
    product_id: string;
    target_audience: 'consumidor' | 'comerciante';
    quantity: number;
    supplier_id: string;
    logistics_mode: 'aereo_consol' | 'maritimo_lcl' | 'aereo_express';
    unit_offer_price_mxn: number;
  }) =>
    requestJson<{ offer: Record<string, unknown>; approval: ApprovalRecord; langgraph_run_id: string }>(
      '/api/offers',
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  decideApproval: (approvalId: string, decision: 'approved' | 'rejected', humanName: string, note: string) =>
    requestJson<{ approval: ApprovalRecord; audit_event: AuditEventRecord }>(
      `/api/approvals/${approvalId}/decide`,
      {
        method: 'POST',
        body: JSON.stringify({
          decision,
          decided_by_human: humanName,
          decision_note: note,
        }),
      },
    ),
  connectStore: (platform: 'shopify' | 'magento_adobe_commerce' | 'woocommerce', storeName: string, storeDomain: string) =>
    requestJson<{ store: StoreConnection }>('/api/stores/connect', {
      method: 'POST',
      body: JSON.stringify({ platform, store_name: storeName, store_domain: storeDomain, mode: 'demo' }),
    }),
  pushStoreRecommendation: (storeId: string, productId: string, priceMxn: number) =>
    requestJson<{ store_product: StoreProduct; approval: ApprovalRecord }>(
      `/api/stores/${storeId}/recommendations`,
      {
        method: 'POST',
        body: JSON.stringify({ product_id: productId, suggested_price_mxn: priceMxn }),
      },
    ),
  evaluateModels: () =>
    requestJson<OverviewPayload['model_governance']>('/api/models/evaluate', {
      method: 'POST',
      body: JSON.stringify({}),
    }),
  getAuditLedger: (limit = 80) =>
    requestJson<{
      chain_verification: { valid: boolean; checked_events: number; head_hash?: string };
      events: AuditEventRecord[];
    }>(`/api/audit-ledger?limit=${limit}`),
  getSDDWorkspaces: () =>
    requestJson<{
      active_snapshot: WorkspaceSnapshot;
      snapshots: WorkspaceSnapshot[];
      presets: Record<string, WorkspaceSpec>;
    }>('/api/sdd/workspaces'),
  compileSDD: (payload: { workspace_id: string; prompt?: string; spec_override?: WorkspaceSpec; use_llm?: boolean }) =>
    requestJson<{
      compiled_spec: WorkspaceSpec;
      verification_report: SDDVerificationReport;
      candidate_snapshot: WorkspaceSnapshot | null;
    }>('/api/sdd/compile', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  applySDD: (workspaceId: string, snapshotId: string) =>
    requestJson<{ active_snapshot: WorkspaceSnapshot }>(`/api/sdd/workspaces/${workspaceId}/apply`, {
      method: 'POST',
      body: JSON.stringify({ snapshot_id: snapshotId, author: 'FDE User' }),
    }),
  rollbackSDD: (workspaceId: string, targetSnapshotId?: string) =>
    requestJson<{ active_snapshot: WorkspaceSnapshot }>(`/api/sdd/workspaces/${workspaceId}/rollback`, {
      method: 'POST',
      body: JSON.stringify({ target_snapshot_id: targetSnapshotId ?? null, author: 'FDE User' }),
    }),
};
