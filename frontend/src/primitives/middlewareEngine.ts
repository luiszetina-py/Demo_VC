/* Deterministic Client-Side Safe Middleware Pipeline AST Evaluator */

import type { LiveEvidenceItem, MiddlewareFilterRule, WorkspaceSpec } from '../types/paymex';

export interface EvaluableGeoRow {
  state_code: string;
  state_name: string;
  mentions_count: number;
  growth_pct_7d: number;
  signal_type: string;
  sampling_coverage_pct: number;
  opportunity_score: number;
  net_margin_pct: number;
  moq: number;
}

export function applyMiddlewareFilters(
  rows: EvaluableGeoRow[],
  filters: MiddlewareFilterRule[],
): EvaluableGeoRow[] {
  if (!filters || filters.length === 0) return rows;
  return rows.filter((row) =>
    filters.every((rule) => {
      const val = (row as unknown as Record<string, unknown>)[rule.field];
      if (val === undefined) return true;
      switch (rule.operator) {
        case 'eq':
          return val === rule.value;
        case 'neq':
          return val !== rule.value;
        case 'gte':
          return Number(val) >= Number(rule.value);
        case 'lte':
          return Number(val) <= Number(rule.value);
        case 'in':
          return Array.isArray(rule.value) && rule.value.includes(val);
        case 'contains':
          return String(val).toLowerCase().includes(String(rule.value).toLowerCase());
        default:
          return true;
      }
    }),
  );
}

export function applyLiveEvidenceFilters(
  evidences: LiveEvidenceItem[],
  filters: MiddlewareFilterRule[],
): LiveEvidenceItem[] {
  if (!filters || filters.length === 0) return evidences;
  return evidences.filter((ev) =>
    filters.every((rule) => {
      if (rule.field !== 'mode' && rule.field !== 'domain' && rule.field !== 'epistemic_label') {
        return true;
      }
      const val = (ev as unknown as Record<string, unknown>)[rule.field];
      if (val === undefined || val === null) return true;
      switch (rule.operator) {
        case 'eq':
          return val === rule.value;
        case 'neq':
          return val !== rule.value;
        case 'in':
          return Array.isArray(rule.value) && rule.value.includes(val);
        case 'contains':
          return String(val).toLowerCase().includes(String(rule.value).toLowerCase());
        default:
          return true;
      }
    }),
  );
}

export function computeCustomWeightedScore(
  officialScore: number,
  customWeights?: Record<string, number> | null,
): number | null {
  if (!customWeights) return null;
  const values = Object.values(customWeights);
  if (values.length === 0) return null;
  const totalW = values.reduce((a, b) => a + b, 0) || 1;
  // Blend deterministically around the official score components bounded [0, 100]
  const bias = ((customWeights['margen_post_landed'] ?? 0.25) - 0.25) * 28.0
    + ((customWeights['intencion_compra'] ?? 0.25) - 0.25) * 18.0;
  return Math.max(0, Math.min(100, Number((officialScore + bias / totalW).toFixed(1))));
}

export function evaluateDerivedKPIs(
  spec: WorkspaceSpec,
  rows: EvaluableGeoRow[],
  officialNetMarginPct: number,
  officialOpportunityScore: number,
): Array<{ id: string; label: string; value: string; epistemicTag: string }> {
  const filtered = applyMiddlewareFilters(rows, spec.middleware_pipeline.filters);
  return spec.middleware_pipeline.derived_kpis.map((kpi) => {
    switch (kpi.formula_type) {
      case 'count_matching':
        return {
          id: kpi.id,
          label: kpi.label,
          value: `${filtered.length} estados`,
          epistemicTag: kpi.epistemic_tag,
        };
      case 'margin_minus_risk': {
        const haircut = kpi.params?.risk_haircut ?? 2.5;
        return {
          id: kpi.id,
          label: kpi.label,
          value: `${(officialNetMarginPct - haircut).toFixed(1)}%`,
          epistemicTag: kpi.epistemic_tag,
        };
      }
      case 'fx_sensitivity_delta': {
        const shock = kpi.params?.fx_shock_pct ?? 5.0;
        const deltaMargin = -(shock * 0.62);
        return {
          id: kpi.id,
          label: kpi.label,
          value: `${deltaMargin.toFixed(1)}% margen`,
          epistemicTag: kpi.epistemic_tag,
        };
      }
      case 'weighted_opportunity':
      default: {
        const custom = computeCustomWeightedScore(
          officialOpportunityScore,
          spec.middleware_pipeline.custom_weights,
        );
        return {
          id: kpi.id,
          label: kpi.label,
          value: custom !== null ? `${custom} (Oficial: ${officialOpportunityScore})` : `${officialOpportunityScore}/100`,
          epistemicTag: kpi.epistemic_tag,
        };
      }
    }
  });
}
