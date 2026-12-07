import React, { useState } from 'react';
import { EpistemicBadge } from '../components/EpistemicBadge';
import type { ScreenTab } from '../components/TopNavBar';
import { MexicoGeoRadarMap } from '../primitives/primitives/MexicoGeoRadarMap';
import type { OverviewPayload, SwarmRunRecord } from '../types/paymex';

interface RadarViewProps {
  overview: OverviewPayload;
  intelligenceMode?: 'demo' | 'live';
  activeLiveRun?: SwarmRunRecord | null;
  lensActive: boolean;
  onNavigateTab: (tab: ScreenTab) => void;
  onOpenDossier: () => void;
}

export const RadarView: React.FC<RadarViewProps> = ({
  overview,
  intelligenceMode = 'demo',
  activeLiveRun,
  lensActive,
  onNavigateTab,
  onOpenDossier,
}) => {
  const [selectedState, setSelectedState] = useState<string | null>('CDMX');
  const [showEvidence, setShowEvidence] = useState<boolean>(false);
  const demo = overview.demo_dataset;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">Radar de Oportunidades México · 32 Entidades Federativas</h2>
          <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
            {intelligenceMode === 'live' && (
              <span className="badge badge-emerald">
                LIVE activo: {activeLiveRun?.live_query ?? 'Tavily Web'} (Base 32 estados = DEMO controlado)
              </span>
            )}
            <EpistemicBadge label="SIMULACIÓN / DEMO" source="Geo-Demand Intelligence" lensActive={lensActive} />
          </div>
        </div>
        <div className="panel-body">
          <MexicoGeoRadarMap
            signals={demo.geo_signals}
            selectedStateCode={selectedState}
            onSelectState={setSelectedState}
            lensActive={lensActive}
          />
        </div>
      </section>

      {/* Product Card with Mandatory Sections A..G */}
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Tarjeta Estructurada de Producto (Secciones A–G) · {demo.product.name}</h3>
          <span className="badge badge-amber">DEMO - DATOS SIMULADOS</span>
        </div>
        <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="grid-12" style={{ gap: 10 }}>
            <div className="col-span-4 kpi-box">
              <div className="kpi-label">A) Identidad</div>
              <div style={{ fontWeight: 700, marginTop: 4 }}>{demo.product.name}</div>
              <div className="mono" style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                SKU {demo.product.sku_root} · HS {demo.product.hs_code_tentative} · {demo.variants.length} variantes
              </div>
              <div style={{ fontSize: 11.5, marginTop: 4 }}>{demo.product.description}</div>
            </div>

            <div className="col-span-4 kpi-box">
              <div className="kpi-label">B) Tendencia (Heurístico vs Baseline)</div>
              <div className="kpi-value" style={{ color: 'var(--cyan)' }}>
                Momentum {demo.trend_score.trend_momentum_score}/100 · Opp {demo.trend_score.product_opportunity_score}/100
              </div>
              <div style={{ fontSize: 11, color: 'var(--amber)', marginTop: 4 }}>
                {demo.trend_score.calibration_disclosure}
              </div>
              <div className="mono" style={{ fontSize: 11, marginTop: 4 }}>
                {demo.trend_score.baseline_comparison_multiplier}x sobre baseline histórico
              </div>
            </div>

            <div className="col-span-4 kpi-box">
              <div className="kpi-label">E) Influencia & F) Oferta</div>
              <div style={{ fontSize: 11.5, marginTop: 4 }}>
                <strong>Creadores:</strong> {demo.creators.map((c) => c.handle).join(', ')}
              </div>
              <div style={{ fontSize: 11.5, marginTop: 4 }}>
                <strong>Mejor oferta:</strong> ${demo.quotes[0].unit_price_usd.toFixed(2)} USD {demo.quotes[0].incoterm} (MOQ {demo.quotes[0].moq}) → Landed ${demo.landed_cost_air.unit_landed_cost_mxn.toFixed(2)} MXN
              </div>
              <div style={{ fontSize: 11, color: 'var(--emerald)', marginTop: 4 }}>
                Entrega aérea: {demo.delivery_air.total_days_min}–{demo.delivery_air.total_days_max} días · Marítimo: {demo.delivery_sea.total_days_min}–{demo.delivery_sea.total_days_max} días (por confirmar)
              </div>
            </div>

            <div className="col-span-6 kpi-box">
              <div className="kpi-label">C) Hipótesis</div>
              <div style={{ fontSize: 12, marginTop: 4 }}>{demo.hypothesis.statement}</div>
            </div>

            <div className="col-span-6 kpi-box">
              <div className="kpi-label">D) Tesis (Comunicación al Usuario)</div>
              <div style={{ fontSize: 11.5, marginTop: 4 }}>{demo.hypothesis.user_facing_summary}</div>
            </div>
          </div>

          {/* G) Mandatory 6 Actions */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, paddingTop: 6, borderTop: '1px solid var(--border-hairline)' }}>
            <span className="kpi-label" style={{ alignSelf: 'center', marginRight: 6 }}>G) Acciones:</span>
            <button type="button" className="btn btn-sm btn-primary" onClick={() => onNavigateTab('product')}>
              Ver tesis completa
            </button>
            <button type="button" className="btn btn-sm" onClick={() => onNavigateTab('product')}>
              Comparar proveedores asiáticos
            </button>
            <button type="button" className="btn btn-sm" onClick={() => onNavigateTab('consumer_mobile')}>
              Solicitar cotización
            </button>
            <button type="button" className="btn btn-sm btn-emerald" onClick={() => onNavigateTab('control_room')}>
              Preparar compra / importar (HITL)
            </button>
            <button type="button" className="btn btn-sm" onClick={() => onNavigateTab('merchant')}>
              Conectar a mi tienda
            </button>
            <button type="button" className="btn btn-sm" onClick={() => setShowEvidence((v) => !v)}>
              {showEvidence ? 'Ocultar evidencia' : 'Ver evidencia'}
            </button>
            <button type="button" className="btn btn-sm" onClick={onOpenDossier}>
              Exportar Dossier / RFQ
            </button>
          </div>

          {showEvidence && (
            <div style={{ padding: 10, background: 'var(--bg-inset)', border: '1px solid var(--border-hairline)', borderRadius: 4, fontSize: 11.5 }}>
              <strong>Evidencia trazable ({demo.comment_summary.unique_comments} comentarios únicos · 32 estados · 3 proveedores):</strong>{' '}
              {demo.trend_score.contradictions_detected.join(' | ')}
            </div>
          )}
        </div>
      </section>
    </div>
  );
};
