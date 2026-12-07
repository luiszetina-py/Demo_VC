import React, { useState } from 'react';
import { paymexApi } from '../../api/client';
import type {
  DeliveryEstimate,
  LandedCostEstimate,
  MonteCarloSummary,
  ParetoPoint,
  PolicyRecommendation,
} from '../../types/paymex';

interface WhatIfStressSimulatorProps {
  productId: string;
  initialLanded: LandedCostEstimate;
  initialDelivery: DeliveryEstimate;
  initialPolicy: PolicyRecommendation;
  onResultUpdated?: (res: {
    landed_cost: LandedCostEstimate;
    delivery_estimate: DeliveryEstimate;
    monte_carlo: MonteCarloSummary;
    policy: PolicyRecommendation;
    pareto_frontier: ParetoPoint[];
  }) => void;
}

export const WhatIfStressSimulator: React.FC<WhatIfStressSimulatorProps> = ({
  productId,
  initialLanded,
  initialDelivery,
  initialPolicy,
  onResultUpdated,
}) => {
  const [fx, setFx] = useState<number>(initialLanded.fx_rate_usd_mxn);
  const [igi, setIgi] = useState<number>(initialLanded.igi_rate_pct);
  const [qty, setQty] = useState<number>(initialLanded.quantity);
  const [retail, setRetail] = useState<number>(initialLanded.estimated_retail_price_mxn);
  const [freightMult, setFreightMult] = useState<number>(1.0);
  const [mode, setMode] = useState<'aereo_consol' | 'maritimo_lcl' | 'aereo_express'>('aereo_consol');
  const [invOk, setInvOk] = useState<boolean>(true);
  const [logOk, setLogOk] = useState<boolean>(true);
  const [kycOk, setKycOk] = useState<boolean>(true);
  const [benefFlag, setBenefFlag] = useState<boolean>(false);

  const [loading, setLoading] = useState<boolean>(false);
  const [liveDelivery, setLiveDelivery] = useState<DeliveryEstimate>(initialDelivery);
  const [liveLanded, setLiveLanded] = useState<LandedCostEstimate>(initialLanded);
  const [livePolicy, setLivePolicy] = useState<PolicyRecommendation>(initialPolicy);

  const runSimulation = async (overrides?: Partial<{
    fx: number;
    igi: number;
    qty: number;
    retail: number;
    freightMult: number;
    mode: 'aereo_consol' | 'maritimo_lcl' | 'aereo_express';
    invOk: boolean;
    logOk: boolean;
    kycOk: boolean;
    benefFlag: boolean;
  }>) => {
    const next = {
      fx,
      igi,
      qty,
      retail,
      freightMult,
      mode,
      invOk,
      logOk,
      kycOk,
      benefFlag,
      ...overrides,
    };
    setLoading(true);
    try {
      const res = await paymexApi.simulateWhatIf(productId, {
        supplier_id: 'sup_vertex_shenzhen_demo',
        quote_id: 'quote_vertex_fob_300',
        quantity: next.qty,
        fx_rate_usd_mxn: next.fx,
        igi_rate_pct: next.igi,
        freight_multiplier: next.freightMult,
        retail_price_mxn: next.retail,
        logistics_mode: next.mode,
        inventory_confirmed: next.invOk,
        logistics_quote_confirmed: next.logOk,
        kyc_verified: next.kycOk,
        beneficiary_changed_unverified: next.benefFlag,
        monte_carlo_trials: 500,
      });
      setLiveLanded(res.landed_cost);
      setLiveDelivery(res.delivery_estimate);
      setLivePolicy(res.policy);
      onResultUpdated?.(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
        <span className="badge badge-cyan">Cálculo Determinista Python + Monte Carlo 500 corridas</span>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          disabled={loading}
          onClick={() => runSimulation()}
        >
          {loading ? 'Recalculando...' : 'Recalcular Simulador What-If'}
        </button>
      </div>

      {/* Sliders Grid */}
      <div className="grid-12" style={{ gap: 10 }}>
        <div className="col-span-6 kpi-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
            <span>Tipo de cambio USD/MXN</span>
            <span className="mono" style={{ color: 'var(--cyan)' }}>${fx.toFixed(2)}</span>
          </div>
          <input
            type="range"
            min={16.5}
            max={25.0}
            step={0.15}
            value={fx}
            style={{ width: '100%' }}
            onChange={(e) => {
              const v = Number(e.target.value);
              setFx(v);
              void runSimulation({ fx: v });
            }}
          />
        </div>

        <div className="col-span-6 kpi-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
            <span>Arancel IGI México (%)</span>
            <span className="mono" style={{ color: 'var(--cyan)' }}>{igi.toFixed(0)}%</span>
          </div>
          <input
            type="range"
            min={0}
            max={35}
            step={1}
            value={igi}
            style={{ width: '100%' }}
            onChange={(e) => {
              const v = Number(e.target.value);
              setIgi(v);
              void runSimulation({ igi: v });
            }}
          />
        </div>

        <div className="col-span-4 kpi-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
            <span>Cantidad Lote (MOQ)</span>
            <span className="mono">{qty} u</span>
          </div>
          <input
            type="range"
            min={150}
            max={1000}
            step={50}
            value={qty}
            style={{ width: '100%' }}
            onChange={(e) => {
              const v = Number(e.target.value);
              setQty(v);
              void runSimulation({ qty: v });
            }}
          />
        </div>

        <div className="col-span-6 kpi-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
            <span>Precio Venta Objetivo MXN</span>
            <span className="mono">${retail.toFixed(0)}</span>
          </div>
          <input
            type="range"
            min={850}
            max={1690}
            step={20}
            value={retail}
            style={{ width: '100%' }}
            onChange={(e) => {
              const v = Number(e.target.value);
              setRetail(v);
              void runSimulation({ retail: v });
            }}
          />
        </div>

        <div className="col-span-6 kpi-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
            <span>Factor Flete Internacional</span>
            <span className="mono">{freightMult.toFixed(2)}x</span>
          </div>
          <input
            type="range"
            min={0.7}
            max={2.2}
            step={0.1}
            value={freightMult}
            style={{ width: '100%' }}
            onChange={(e) => {
              const v = Number(e.target.value);
              setFreightMult(v);
              void runSimulation({ freightMult: v });
            }}
          />
        </div>

        <div className="col-span-12 kpi-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
            <span>Ruta Logística Asia→MX</span>
          </div>
          <select
            className="select"
            aria-label="Ruta Logística"
            value={mode}
            onChange={(e) => {
              const m = e.target.value as 'aereo_consol' | 'maritimo_lcl' | 'aereo_express';
              setMode(m);
              void runSimulation({ mode: m });
            }}
          >
            <option value="aereo_consol">Aéreo Consolidado (19–26d)</option>
            <option value="maritimo_lcl">Marítimo LCL (35–46d · bloquea &lt;30d)</option>
          </select>
        </div>
      </div>

      {/* Hard-Rule Evidence Checkboxes */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 12,
          padding: 8,
          background: 'var(--bg-inset)',
          border: '1px solid var(--border-hairline)',
          borderRadius: 4,
          fontSize: 11.5,
        }}
      >
        <label style={{ display: 'flex', alignItems: 'center', gap: 5, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={invOk}
            onChange={(e) => {
              setInvOk(e.target.checked);
              void runSimulation({ invOk: e.target.checked });
            }}
          />
          Inventario proveedor confirmado
        </label>
        <label style={{ display: 'flex', alignItems: 'center', gap: 5, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={logOk}
            onChange={(e) => {
              setLogOk(e.target.checked);
              void runSimulation({ logOk: e.target.checked });
            }}
          />
          Cotización logística vigente
        </label>
        <label style={{ display: 'flex', alignItems: 'center', gap: 5, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={kycOk}
            onChange={(e) => {
              setKycOk(e.target.checked);
              void runSimulation({ kycOk: e.target.checked });
            }}
          />
          KYC proveedor verificado
        </label>
        <label style={{ display: 'flex', alignItems: 'center', gap: 5, cursor: 'pointer', color: benefFlag ? '#F87171' : 'inherit' }}>
          <input
            type="checkbox"
            checked={benefFlag}
            onChange={(e) => {
              setBenefFlag(e.target.checked);
              void runSimulation({ benefFlag: e.target.checked });
            }}
          />
          Simular cambio de beneficiario bancario sin verificar
        </label>
      </div>

      {/* Live Gate <30d + Policy Output */}
      <div
        style={{
          padding: 10,
          borderRadius: 4,
          background: liveDelivery.under_30_days_eligible
            ? 'rgba(16, 185, 129, 0.09)'
            : 'rgba(245, 158, 11, 0.10)',
          border: liveDelivery.under_30_days_eligible
            ? '1px solid rgba(16, 185, 129, 0.35)'
            : '1px solid rgba(245, 158, 11, 0.35)',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
          <div>
            <strong>Compuerta &lt;30 días: </strong>
            <span className="mono">
              {liveDelivery.under_30_days_eligible ? 'ELEGIBLE <30d' : 'BLOQUEADO — POR CONFIRMAR'}
            </span>
            <div style={{ fontSize: 11.5, marginTop: 2 }}>{liveDelivery.promise_text}</div>
          </div>
          <div style={{ textAlign: 'right' }}>
            <span className={`badge ${livePolicy.action === 'BUY NOW' ? 'badge-emerald' : livePolicy.action === 'DO NOT BUY' ? 'badge-crimson' : 'badge-amber'}`}>
              Política: {livePolicy.action}
            </span>
            <div className="mono" style={{ fontSize: 12, marginTop: 4 }}>
              Margen neto: {liveLanded.net_margin_pct.toFixed(1)}% · ${liveLanded.unit_landed_cost_mxn.toFixed(2)} MXN/u
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
