import React from 'react';
import type { SupplierQuote, SupplierRecord, SupplierVerification } from '../../types/paymex';

interface SupplierComparisonGridProps {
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
  onRunDeepAgents?: () => void;
  deepAgentsRunning?: boolean;
}

export const SupplierComparisonGrid: React.FC<SupplierComparisonGridProps> = ({
  suppliers,
  verifications,
  quotes,
  samples,
  onRunDeepAgents,
  deepAgentsRunning,
}) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <div style={{ fontSize: 11.5, color: 'var(--text-secondary)' }}>
          Proveedores ficticios etiquetados DEMO · Prohibido comparar EXW/FOB/CIF/DDP sin normalización · Sin mostrar &quot;desde $X&quot; sin MOQ/vigencia.
        </div>
        {onRunDeepAgents && (
          <button type="button" className="btn btn-primary btn-sm" disabled={deepAgentsRunning} onClick={onRunDeepAgents}>
            {deepAgentsRunning ? 'Ejecutando Deep Agents...' : 'Re-evaluar con LangChain Deep Agents'}
          </button>
        )}
      </div>

      <div style={{ overflowX: 'auto' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Proveedor Asiático (Ficticio DEMO)</th>
              <th>Estado KYC & Cuenta</th>
              <th>Cotización Original (Incoterm + MOQ + Vigencia)</th>
              <th>Equivalente Normalizado FOB</th>
              <th>Muestra & Calidad</th>
              <th>Estados de Oferta Explícitos</th>
            </tr>
          </thead>
          <tbody>
            {suppliers.map((sup) => {
              const ver = verifications[sup.id];
              const q = quotes.find((item) => item.supplier_id === sup.id);
              const smp = samples.find((item) => item.supplier_id === sup.id);
              const kycBadge = ver?.kyc_status === 'verificado' ? 'badge-emerald' : 'badge-crimson';

              return (
                <tr key={sup.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{sup.name}</div>
                    <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                      {sup.city}, {sup.country} · {sup.years_operating} años · On-time {sup.on_time_rate_pct}%
                    </div>
                  </td>
                  <td>
                    <span className={`badge ${kycBadge}`}>KYC: {ver?.kyc_status ?? 'pendiente'}</span>
                    {ver?.beneficiary_change_flagged && (
                      <div style={{ marginTop: 4 }}>
                        <span className="badge badge-crimson">BLOQUEO: Cuenta beneficiaria sin verificar</span>
                      </div>
                    )}
                    {ver?.missing_docs?.length > 0 && (
                      <div style={{ fontSize: 10.5, color: '#FBBF24', marginTop: 3 }}>
                        Falta: {ver.missing_docs.join(', ')}
                      </div>
                    )}
                  </td>
                  <td>
                    {q ? (
                      <div>
                        <div className="mono" style={{ fontWeight: 700 }}>
                          ${q.unit_price_usd.toFixed(2)} {q.currency} {q.incoterm} · MOQ {q.moq} u
                        </div>
                        <div style={{ fontSize: 10.5, color: 'var(--text-secondary)' }}>
                          {q.variant_spec} · Vigente hasta {q.valid_until.slice(0, 10)}
                        </div>
                        <div className="mono" style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
                          Escalas: {q.price_tiers.map((t) => `${t.min_qty}+=$${t.unit_price_usd}`).join(' | ')}
                        </div>
                      </div>
                    ) : (
                      'Sin cotización'
                    )}
                  </td>
                  <td>
                    {q && (
                      <div>
                        <span className="badge badge-cyan">
                          FOB Eq: ${q.normalized_fob_equivalent_usd.toFixed(2)} USD
                        </span>
                        <div style={{ fontSize: 10.5, color: 'var(--text-secondary)', marginTop: 3 }}>
                          {q.normalization_notes}
                        </div>
                      </div>
                    )}
                  </td>
                  <td>
                    {smp && (
                      <div>
                        <span className={`badge ${smp.status === 'validada' ? 'badge-emerald' : smp.status === 'solicitada' ? 'badge-amber' : 'badge-slate'}`}>
                          Muestra: {smp.status}
                        </span>
                        {smp.inspection_score !== null && (
                          <div className="mono" style={{ fontSize: 11, marginTop: 3 }}>
                            Score AQL: {smp.inspection_score}/100
                          </div>
                        )}
                        <div style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>{smp.notes}</div>
                      </div>
                    )}
                  </td>
                  <td>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 3 }}>
                      {sup.lifecycle_states.map((st) => (
                        <span key={st} className="badge badge-slate">{st}</span>
                      ))}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
