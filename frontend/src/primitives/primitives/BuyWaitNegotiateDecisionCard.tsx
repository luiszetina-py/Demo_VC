import React from 'react';
import { EpistemicBadge } from '../../components/EpistemicBadge';
import type { PolicyRecommendation } from '../../types/paymex';

interface BuyWaitNegotiateDecisionCardProps {
  policy: PolicyRecommendation;
  onStageOffer?: () => void;
  lensActive?: boolean;
}

const ACTION_COLOR: Record<string, string> = {
  'BUY NOW': 'badge-emerald',
  NEGOTIATE: 'badge-amber',
  WAIT: 'badge-amber',
  'CHANGE SUPPLIER': 'badge-crimson',
  'CHANGE QUANTITY': 'badge-cyan',
  'DO NOT BUY': 'badge-crimson',
};

export const BuyWaitNegotiateDecisionCard: React.FC<BuyWaitNegotiateDecisionCardProps> = ({
  policy,
  onStageOffer,
  lensActive,
}) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span
            className={`badge ${ACTION_COLOR[policy.action] ?? 'badge-slate'}`}
            style={{ fontSize: 13, padding: '4px 10px' }}
          >
            {policy.action}
          </span>
          <EpistemicBadge label="ESTIMACIÓN DEL MODELO" source="Transaction Optimizer Policy" lensActive={lensActive} />
        </div>
        <span className="mono" style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
          Confianza: {(policy.confidence * 100).toFixed(0)}% · Vigencia cotización: {policy.quote_valid_until.slice(0, 10)}
        </span>
      </div>

      <div style={{ fontSize: 12.5 }}>
        <strong>Razón principal:</strong> {policy.primary_reason}
      </div>
      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
        <strong>Mejor alternativa:</strong> {policy.best_alternative}
      </div>

      <div className="kpi-strip">
        <div className="kpi-box">
          <div className="kpi-label">Costo Total Esperado</div>
          <div className="kpi-value">${policy.expected_total_cost_mxn.toLocaleString('es-MX')} MXN</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Rango Margen Neto (P10–P50–P90)</div>
          <div className="kpi-value" style={{ fontSize: 13 }}>
            {policy.expected_margin_pct_low.toFixed(1)}% · {policy.expected_margin_pct_mid.toFixed(1)}% · {policy.expected_margin_pct_high.toFixed(1)}%
          </div>
        </div>
      </div>

      {policy.hard_blocks_triggered.length > 0 && (
        <div
          style={{
            padding: 8,
            background: 'rgba(239, 68, 68, 0.10)',
            border: '1px solid rgba(239, 68, 68, 0.35)',
            borderRadius: 4,
            fontSize: 11.5,
            color: '#FCA5A5',
          }}
        >
          <strong>Bloqueos duros activos:</strong> {policy.hard_blocks_triggered.join(' | ')}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 8, fontSize: 11.5 }}>
        <div className="kpi-box">
          <div className="kpi-label">Riesgos & Datos Faltantes</div>
          <ul style={{ margin: '4px 0 0 16px', padding: 0, color: 'var(--text-secondary)' }}>
            {policy.key_risks.map((r) => <li key={r}>{r}</li>)}
            {policy.missing_data.map((m) => <li key={m} style={{ color: '#FBBF24' }}>Faltante: {m}</li>)}
          </ul>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Condiciones de Cambio de Decisión</div>
          <ul style={{ margin: '4px 0 0 16px', padding: 0, color: 'var(--text-secondary)' }}>
            {policy.change_conditions.map((c) => <li key={c}>{c}</li>)}
          </ul>
        </div>
      </div>

      {onStageOffer && (
        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          <button type="button" className="btn btn-primary btn-sm" onClick={onStageOffer}>
            Preparar Oferta Borrador → Solicitar Aprobación HITL
          </button>
        </div>
      )}
    </div>
  );
};
