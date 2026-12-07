import React from 'react';
import { EpistemicBadge } from '../../components/EpistemicBadge';
import type { LandedCostEstimate } from '../../types/paymex';

interface LandedCostBreakdownMatrixProps {
  landedCost: LandedCostEstimate;
  lensActive?: boolean;
}

const fmtMXN = (v: number) => `$${v.toLocaleString('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} MXN`;

export const LandedCostBreakdownMatrix: React.FC<LandedCostBreakdownMatrixProps> = ({
  landedCost,
  lensActive,
}) => {
  const rows: Array<{ label: string; total: number; unit: number; note: string }> = [
    { label: `Mercancía (${landedCost.incoterm_source} norm. FOB)`, total: landedCost.merchandise_mxn, unit: landedCost.merchandise_mxn / landedCost.quantity, note: `FX ${landedCost.fx_rate_usd_mxn} MXN/USD` },
    { label: 'Muestras pre-embarque', total: landedCost.samples_mxn, unit: landedCost.samples_mxn / landedCost.quantity, note: 'Validación física' },
    { label: 'Inspección calidad en origen (AQL)', total: landedCost.inspection_mxn, unit: landedCost.inspection_mxn / landedCost.quantity, note: 'Control pre-despacho' },
    { label: 'Embalaje & Etiquetado NOM-004', total: landedCost.packaging_mxn, unit: landedCost.packaging_mxn / landedCost.quantity, note: 'Norma textil MX' },
    { label: 'Flete internacional', total: landedCost.international_freight_mxn, unit: landedCost.international_freight_mxn / landedCost.quantity, note: 'Asia -> Hub MX' },
    { label: 'Seguro de carga internacional', total: landedCost.insurance_mxn, unit: landedCost.insurance_mxn / landedCost.quantity, note: 'Cobertura tránsito' },
    { label: `Arancel IGI (${landedCost.igi_rate_pct.toFixed(1)}%)`, total: landedCost.igi_tariff_mxn, unit: landedCost.igi_tariff_mxn / landedCost.quantity, note: landedCost.tax_engine_version },
    { label: 'DTA (Derecho Trámite Aduanero 8‰)', total: landedCost.dta_mxn, unit: landedCost.dta_mxn / landedCost.quantity, note: 'SAT Aduanas MX' },
    { label: `IVA Importación (${landedCost.iva_rate_pct.toFixed(0)}%)`, total: landedCost.iva_mxn, unit: landedCost.iva_mxn / landedCost.quantity, note: 'Base Aduana + IGI + DTA' },
    { label: 'Agente aduanal & despacho', total: landedCost.customs_broker_mxn, unit: landedCost.customs_broker_mxn / landedCost.quantity, note: 'Honorarios + maniobras' },
    { label: 'Almacenaje & recepción hub MX', total: landedCost.warehousing_mxn, unit: landedCost.warehousing_mxn / landedCost.quantity, note: 'Fulfillment temporal' },
    { label: 'Última milla nacional', total: landedCost.last_mile_mxn, unit: landedCost.last_mile_mxn / landedCost.quantity, note: 'Entrega en México' },
    { label: 'Comisiones plataforma & pago regulado', total: landedCost.platform_and_payment_fees_mxn, unit: landedCost.platform_and_payment_fees_mxn / landedCost.quantity, note: 'SPEI / Tarjeta (0 cripto)' },
    { label: 'Colchón volatilidad FX (2.0%)', total: landedCost.fx_buffer_mxn, unit: landedCost.fx_buffer_mxn / landedCost.quantity, note: 'Cobertura tipo cambio' },
    { label: 'Contingencia operativa (2.5%)', total: landedCost.contingency_mxn, unit: landedCost.contingency_mxn / landedCost.quantity, note: 'Reserva imprevistos' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <EpistemicBadge
            label={landedCost.provenance?.epistemic_label ?? 'SIMULACIÓN / DEMO'}
            source={landedCost.tax_engine_version}
            formula={landedCost.provenance?.formula_or_method}
            lensActive={lensActive}
          />
          <span className={`badge ${landedCost.is_cost_confirmed ? 'badge-emerald' : 'badge-amber'}`}>
            {landedCost.is_cost_confirmed ? 'COSTO CONFIRMADO' : 'COSTO ESTIMADO / POR CONFIRMAR'}
          </span>
        </div>
        <span className="mono" style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
          Motor: {landedCost.tax_engine_version} · Lote: {landedCost.quantity} u
        </span>
      </div>

      <div className="kpi-strip">
        <div className="kpi-box">
          <div className="kpi-label">Landed Cost Total</div>
          <div className="kpi-value">{fmtMXN(landedCost.total_landed_cost_mxn)}</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Costo Unitario Puesto MX</div>
          <div className="kpi-value" style={{ color: 'var(--cyan)' }}>
            {fmtMXN(landedCost.unit_landed_cost_mxn)}
          </div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Margen Bruto</div>
          <div className="kpi-value">{landedCost.gross_margin_pct.toFixed(1)}%</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Margen Neto Real</div>
          <div
            className="kpi-value"
            style={{ color: landedCost.net_margin_pct >= 18 ? 'var(--emerald)' : 'var(--amber)' }}
          >
            {landedCost.net_margin_pct.toFixed(1)}% ({fmtMXN(landedCost.net_margin_mxn)}/u)
          </div>
        </div>
      </div>

      {landedCost.unknown_critical_costs.length > 0 && (
        <div
          style={{
            padding: '7px 10px',
            background: 'rgba(239,68,68,0.10)',
            border: '1px solid rgba(239,68,68,0.35)',
            borderRadius: 4,
            fontSize: 11.5,
            color: '#FCA5A5',
          }}
        >
          <strong>Costos críticos pendientes:</strong> {landedCost.unknown_critical_costs.join(' · ')}
        </div>
      )}

      <div style={{ overflowX: 'auto' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Rubro Transparente (100% desglosado)</th>
              <th>Nota</th>
              <th style={{ textAlign: 'right' }}>Unitario</th>
              <th style={{ textAlign: 'right' }}>Total Lote</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.label}>
                <td>{r.label}</td>
                <td style={{ color: 'var(--text-muted)', fontSize: 11 }}>{r.note}</td>
                <td className="mono" style={{ textAlign: 'right' }}>{fmtMXN(r.unit)}</td>
                <td className="mono" style={{ textAlign: 'right' }}>{fmtMXN(r.total)}</td>
              </tr>
            ))}
            <tr style={{ background: 'rgba(0, 212, 255, 0.08)', fontWeight: 700 }}>
              <td colSpan={2}>TOTAL LANDED COST PUESTO EN MÉXICO</td>
              <td className="mono" style={{ textAlign: 'right', color: 'var(--cyan)' }}>
                {fmtMXN(landedCost.unit_landed_cost_mxn)}
              </td>
              <td className="mono" style={{ textAlign: 'right', color: 'var(--cyan)' }}>
                {fmtMXN(landedCost.total_landed_cost_mxn)}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
};
