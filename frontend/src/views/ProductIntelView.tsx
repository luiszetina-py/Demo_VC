import React, { useState } from 'react';
import { paymexApi } from '../api/client';
import { BuyWaitNegotiateDecisionCard } from '../primitives/primitives/BuyWaitNegotiateDecisionCard';
import { HypothesisThesisBrief } from '../primitives/primitives/HypothesisThesisBrief';
import { LandedCostBreakdownMatrix } from '../primitives/primitives/LandedCostBreakdownMatrix';
import { ParetoFrontierChart } from '../primitives/primitives/ParetoFrontierChart';
import { SupplierComparisonGrid } from '../primitives/primitives/SupplierComparisonGrid';
import { WhatIfStressSimulator } from '../primitives/primitives/WhatIfStressSimulator';
import type { OverviewPayload } from '../types/paymex';
import type { ScreenTab } from '../components/TopNavBar';

interface ProductIntelViewProps {
  overview: OverviewPayload;
  lensActive: boolean;
  onOpenDossier: () => void;
  onNavigateTab: (tab: ScreenTab) => void;
  onRefresh: () => void;
}

export const ProductIntelView: React.FC<ProductIntelViewProps> = ({
  overview,
  lensActive,
  onOpenDossier,
  onNavigateTab,
  onRefresh,
}) => {
  const demo = overview.demo_dataset;
  const [liveLanded, setLiveLanded] = useState(demo.landed_cost_air);
  const [livePolicy, setLivePolicy] = useState(demo.policy_air);
  const [livePareto, setLivePareto] = useState(demo.pareto_points);
  const [liveMC, setLiveMC] = useState(demo.monte_carlo_air);
  const [deepRunning, setDeepRunning] = useState(false);
  const [deepNote, setDeepNote] = useState<string | null>(null);

  const handleRunDeepAgents = async () => {
    setDeepRunning(true);
    setDeepNote(null);
    try {
      const res = await paymexApi.sourceProduct(demo.product.id, liveLanded.quantity, true);
      const sw = res.deep_agents_swarm as { engine?: string; synthesis?: string };
      setDeepNote(`${sw?.engine ?? 'DeepAgents'}: ${sw?.synthesis ?? 'Completado'}`);
      onRefresh();
    } finally {
      setDeepRunning(false);
    }
  };

  const handleStageOffer = async () => {
    await paymexApi.createOffer({
      product_id: demo.product.id,
      target_audience: 'comerciante',
      quantity: liveLanded.quantity,
      supplier_id: 'sup_vertex_shenzhen_demo',
      logistics_mode: 'aereo_consol',
      unit_offer_price_mxn: liveLanded.estimated_retail_price_mxn,
    });
    onRefresh();
    onNavigateTab('control_room');
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      {/* Header + 7/14/30d Forecast + 10-Point Validation */}
      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">
            Inteligencia de Producto · {demo.product.name} ({demo.product.sku_root})
          </h2>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <span className="badge badge-amber">DEMO - DATOS SIMULADOS</span>
            <button type="button" className="btn btn-sm btn-primary" onClick={onOpenDossier}>
              Exportar Executive Dossier &amp; RFQ
            </button>
          </div>
        </div>
        <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div className="grid-12" style={{ gap: 10 }}>
            <div className="col-span-6 kpi-box">
              <div className="kpi-label">Pronóstico Condicionado 7 / 14 / 30 Días (AG-18)</div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8, marginTop: 6 }}>
                {demo.forecast.horizons.map((h) => (
                  <div key={h.horizon_days} style={{ padding: 8, background: 'var(--bg-panel)', borderRadius: 4, border: '1px solid var(--border-hairline)' }}>
                    <div className="mono" style={{ fontSize: 11, color: 'var(--cyan)' }}>{h.horizon_days} días</div>
                    <div className="mono" style={{ fontSize: 14, fontWeight: 700 }}>{h.expected_units_mid} u</div>
                    <div className="mono" style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
                      IC: [{h.expected_units_low}–{h.expected_units_high}]
                    </div>
                  </div>
                ))}
              </div>
              <div style={{ fontSize: 11, color: 'var(--amber)', marginTop: 6 }}>{demo.forecast.epistemic_warning}</div>
            </div>

            <div className="col-span-6 kpi-box">
              <div className="kpi-label">Validación de 10 Puntos por Producto</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginTop: 6 }}>
                {Object.entries(demo.product.ten_point_validation).map(([k, v]) => (
                  <span
                    key={k}
                    className={`badge ${v.status === 'pass' ? 'badge-emerald' : 'badge-amber'}`}
                    title={v.detail}
                  >
                    {k}: {v.status}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Hypothesis & Thesis Brief */}
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Hipótesis, Tesis &amp; Lente Epistémica</h3>
        </div>
        <div className="panel-body">
          <HypothesisThesisBrief
            hypothesis={demo.hypothesis}
            trendScore={demo.trend_score}
            lensActive={lensActive}
          />
        </div>
      </section>

      {/* Asia Suppliers Comparison */}
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Comparador de Proveedores Asiáticos (KYC + Incoterms Normalizados)</h3>
        </div>
        <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {deepNote && (
            <div style={{ padding: 9, background: 'rgba(0,212,255,0.08)', border: '1px solid rgba(0,212,255,0.35)', borderRadius: 4, fontSize: 11.5 }}>
              {deepNote}
            </div>
          )}
          <SupplierComparisonGrid
            suppliers={demo.suppliers}
            verifications={demo.verifications}
            quotes={demo.quotes}
            samples={demo.samples}
            onRunDeepAgents={handleRunDeepAgents}
            deepAgentsRunning={deepRunning}
          />
        </div>
      </section>

      {/* Landed Cost + Interactive What-If Simulator */}
      <div className="grid-12">
        <section className="panel col-span-6">
          <div className="panel-header">
            <h3 className="panel-title">Costo Puesto en México (16 Rubros Transparentes)</h3>
          </div>
          <div className="panel-body">
            <LandedCostBreakdownMatrix landedCost={liveLanded} lensActive={lensActive} />
          </div>
        </section>

        <section className="panel col-span-6">
          <div className="panel-header">
            <h3 className="panel-title">Simulador Interactivo What-If &amp; Compuerta &lt;30 Días</h3>
          </div>
          <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <WhatIfStressSimulator
              productId={demo.product.id}
              initialLanded={demo.landed_cost_air}
              initialDelivery={demo.delivery_air}
              initialPolicy={demo.policy_air}
              onResultUpdated={(res) => {
                setLiveLanded(res.landed_cost);
                setLivePolicy(res.policy);
                setLivePareto(res.pareto_frontier);
                setLiveMC(res.monte_carlo);
              }}
            />
            <BuyWaitNegotiateDecisionCard policy={livePolicy} onStageOffer={handleStageOffer} lensActive={lensActive} />
          </div>
        </section>
      </div>

      {/* Pareto & Monte Carlo */}
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Frontera de Pareto Multiobjetivo &amp; Simulación Monte Carlo</h3>
        </div>
        <div className="panel-body">
          <ParetoFrontierChart points={livePareto} monteCarlo={liveMC} />
        </div>
      </section>
    </div>
  );
};
