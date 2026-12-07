import React, { useState } from 'react';
import { paymexApi } from '../../api/client';
import type { DeliveryEstimate, HypothesisRecord, ProductRecord, TrendSignal } from '../../types/paymex';

interface MobileConsumerTimelineProps {
  product: ProductRecord;
  hypothesis: HypothesisRecord;
  deliveryAir: DeliveryEstimate;
  deliverySea: DeliveryEstimate;
  geoSignals: TrendSignal[];
  milestones: Array<{ stage: string; label: string; status: string; note: string }>;
  onQuoteRequested?: () => void;
}

export const MobileConsumerTimeline: React.FC<MobileConsumerTimelineProps> = ({
  product,
  hypothesis,
  deliveryAir,
  deliverySea,
  geoSignals,
  milestones,
  onQuoteRequested,
}) => {
  const [selectedState, setSelectedState] = useState<string>('CDMX');
  const [consentLocal, setConsentLocal] = useState<boolean>(false);
  const [routeChoice, setRouteChoice] = useState<'air' | 'sea'>('air');
  const [quoteStatus, setQuoteStatus] = useState<string | null>(null);
  const [requesting, setRequesting] = useState<boolean>(false);

  const stateSignal = geoSignals.find((s) => s.state_code === selectedState) ?? geoSignals[0];
  const activeDelivery = routeChoice === 'air' ? deliveryAir : deliverySea;

  const handleRequestQuote = async () => {
    setRequesting(true);
    setQuoteStatus(null);
    try {
      const res = await paymexApi.createOffer({
        product_id: product.id,
        target_audience: 'consumidor',
        quantity: 1,
        supplier_id: 'sup_vertex_shenzhen_demo',
        logistics_mode: routeChoice === 'air' ? 'aereo_consol' : 'maritimo_lcl',
        unit_offer_price_mxn: product.local_retail_price_mxn,
      });
      setQuoteStatus(
        `Cotización borrador ${String(res.offer.id)} creada. Aprobación HITL pendiente (${res.approval.id}). Sin cargos automáticos.`,
      );
      onQuoteRequested?.();
    } finally {
      setRequesting(false);
    }
  };

  return (
    <div className="mobile-device-frame">
      {/* Mobile Status Header */}
      <div
        style={{
          padding: '10px 14px',
          background: 'var(--bg-elevated)',
          borderBottom: '1px solid var(--border-hairline)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div>
          <div className="mono" style={{ fontSize: 10, color: 'var(--cyan)', fontWeight: 700 }}>
            PAY MEX CONSUMIDOR · MÓVIL
          </div>
          <div style={{ fontWeight: 700, fontSize: 13 }}>{product.name}</div>
        </div>
        <span className="badge badge-amber">DEMO - DATOS SIMULADOS</span>
      </div>

      <div style={{ padding: 14, display: 'flex', flexDirection: 'column', gap: 12 }}>
        {/* Location Consent & Manual State */}
        <div className="kpi-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
            <span style={{ fontSize: 11, fontWeight: 600 }}>Tendencia local en tu estado</span>
            <select
              className="select"
              style={{ width: 'auto', padding: '3px 6px', fontSize: 11 }}
              aria-label="Estado consumidor móvil"
              value={selectedState}
              onChange={(e) => setSelectedState(e.target.value)}
            >
              {geoSignals.slice(0, 12).map((s) => (
                <option key={s.state_code} value={s.state_code}>{s.state_name}</option>
              ))}
            </select>
          </div>
          <label style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: 11, color: 'var(--text-secondary)', cursor: 'pointer' }}>
            <input type="checkbox" checked={consentLocal} onChange={(e) => setConsentLocal(e.target.checked)} />
            Permitir aproximación de ciudad (opcional, cero rastreo)
          </label>
          {stateSignal && (
            <div style={{ fontSize: 11.5, marginTop: 6 }}>
              En <strong>{stateSignal.state_name}</strong>: +{stateSignal.growth_pct_7d.toFixed(1)}% menciones en 7d ({stateSignal.signal_type}).
            </div>
          )}
        </div>

        {/* Why Trending + Price Comparison */}
        <div className="kpi-box">
          <div className="kpi-label">¿Por qué está en tendencia?</div>
          <div style={{ fontSize: 11.5, marginTop: 4 }}>{hypothesis.user_facing_summary}</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginTop: 8 }}>
            <div style={{ padding: 8, background: 'var(--bg-panel)', borderRadius: 4, border: '1px solid var(--border-hairline)' }}>
              <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>Precio Local Referencia</div>
              <div className="mono" style={{ fontSize: 14, fontWeight: 700 }}>$2,450 MXN</div>
            </div>
            <div style={{ padding: 8, background: 'rgba(0,212,255,0.08)', borderRadius: 4, border: '1px solid rgba(0,212,255,0.3)' }}>
              <div style={{ fontSize: 10, color: 'var(--cyan)' }}>Importación Coordinada Pay Mex</div>
              <div className="mono" style={{ fontSize: 14, fontWeight: 700, color: 'var(--cyan)' }}>
                ${product.local_retail_price_mxn.toFixed(0)} MXN
              </div>
            </div>
          </div>
        </div>

        {/* Delivery Mode Toggle (<30d vs por confirmar) */}
        <div className="kpi-box">
          <div style={{ display: 'flex', gap: 6, marginBottom: 6 }}>
            <button
              type="button"
              className={`btn btn-sm ${routeChoice === 'air' ? 'btn-primary' : ''}`}
              style={{ flex: 1 }}
              onClick={() => setRouteChoice('air')}
            >
              Aéreo (19–26d)
            </button>
            <button
              type="button"
              className={`btn btn-sm ${routeChoice === 'sea' ? 'btn-amber' : ''}`}
              style={{ flex: 1 }}
              onClick={() => setRouteChoice('sea')}
            >
              Marítimo (35–46d)
            </button>
          </div>
          <div style={{ fontSize: 11.5, color: activeDelivery.under_30_days_eligible ? '#6EE7B7' : '#FCD34D' }}>
            {activeDelivery.promise_text}
          </div>
        </div>

        {/* 9-Stage End-to-End Timeline */}
        <div className="kpi-box">
          <div className="kpi-label" style={{ marginBottom: 6 }}>
            Línea de tiempo transparente (9 etapas)
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
            {milestones.map((m, idx) => (
              <div key={m.stage} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, padding: '3px 0', borderBottom: '1px solid rgba(148,163,184,0.08)' }}>
                <span>
                  <strong className="mono" style={{ color: m.status === 'completed' ? 'var(--emerald)' : m.status === 'active' ? 'var(--cyan)' : 'var(--text-muted)' }}>
                    {idx + 1}.
                  </strong>{' '}
                  {m.label}
                </span>
                <span className="mono" style={{ fontSize: 10, color: 'var(--text-secondary)' }}>{m.note}</span>
              </div>
            ))}
          </div>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          disabled={requesting}
          onClick={handleRequestQuote}
        >
          {requesting ? 'Preparando borrador...' : 'Solicitar Cotización Personalizada (Sin cargo automático)'}
        </button>

        {quoteStatus && (
          <div style={{ padding: 8, background: 'rgba(16,185,129,0.12)', border: '1px solid rgba(16,185,129,0.35)', borderRadius: 4, fontSize: 11 }}>
            {quoteStatus}
          </div>
        )}
      </div>
    </div>
  );
};
