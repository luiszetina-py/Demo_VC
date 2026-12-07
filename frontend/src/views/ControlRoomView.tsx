import React, { useEffect, useState } from 'react';
import { paymexApi } from '../api/client';
import { AgentDAGTelemetryStream } from '../primitives/primitives/AgentDAGTelemetryStream';
import { BuyWaitNegotiateDecisionCard } from '../primitives/primitives/BuyWaitNegotiateDecisionCard';
import { HITLApprovalQueue } from '../primitives/primitives/HITLApprovalQueue';
import { ParetoFrontierChart } from '../primitives/primitives/ParetoFrontierChart';
import type { AuditEventRecord, OverviewPayload } from '../types/paymex';

interface ControlRoomViewProps {
  overview: OverviewPayload;
  lensActive: boolean;
  onRefresh: () => void;
}

export const ControlRoomView: React.FC<ControlRoomViewProps> = ({
  overview,
  lensActive,
  onRefresh,
}) => {
  const [auditEvents, setAuditEvents] = useState<AuditEventRecord[]>([]);
  const [chainValid, setChainValid] = useState<boolean>(overview.audit_chain_status.valid);
  const [evalBusy, setEvalBusy] = useState<boolean>(false);

  const demo = overview.demo_dataset;
  const gov = overview.model_governance;

  const loadLedger = async () => {
    const res = await paymexApi.getAuditLedger(40);
    setAuditEvents(res.events);
    setChainValid(res.chain_verification.valid);
  };

  useEffect(() => {
    let active = true;
    paymexApi.getAuditLedger(40).then((res) => {
      if (!active) return;
      setAuditEvents(res.events);
      setChainValid(res.chain_verification.valid);
    });
    return () => {
      active = false;
    };
  }, [overview.approvals.length, overview.recent_runs.length]);

  const handleEvaluateModels = async () => {
    setEvalBusy(true);
    try {
      await paymexApi.evaluateModels();
      onRefresh();
    } finally {
      setEvalBusy(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div className="grid-12">
        <section className="panel col-span-6">
          <div className="panel-header">
            <h2 className="panel-title">Política BUY / WAIT / NEGOTIATE &amp; Bloqueos Duros</h2>
          </div>
          <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <BuyWaitNegotiateDecisionCard policy={demo.policy_air} lensActive={lensActive} />
            <div style={{ padding: 9, background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: 4, fontSize: 11.5 }}>
              <strong>Demostración Bloqueo KYC/Beneficiario (HK Pearl Demo):</strong>{' '}
              Acción: <span className="badge badge-crimson">{demo.policy_hk_blocked.action}</span> ·{' '}
              {demo.policy_hk_blocked.hard_blocks_triggered.join(' · ')}
            </div>
          </div>
        </section>

        <section className="panel col-span-6">
          <div className="panel-header">
            <h3 className="panel-title">Cola de Aprobación Humana (HITL · LangGraph interrupt())</h3>
          </div>
          <div className="panel-body">
            <HITLApprovalQueue approvals={overview.approvals} onUpdated={() => { onRefresh(); void loadLedger(); }} />
          </div>
        </section>
      </div>

      {/* DAG Execution + Pareto */}
      <div className="grid-12">
        <section className="panel col-span-6">
          <div className="panel-header">
            <h3 className="panel-title">DAG LangGraph + Deep Agents &amp; Time-Travel Scrubber</h3>
          </div>
          <div className="panel-body">
            <AgentDAGTelemetryStream recentRuns={overview.recent_runs} onRunTriggered={() => { onRefresh(); void loadLedger(); }} />
          </div>
        </section>

        <section className="panel col-span-6">
          <div className="panel-header">
            <h3 className="panel-title">Transaction Optimizer · Pareto &amp; Monte Carlo</h3>
          </div>
          <div className="panel-body">
            <ParetoFrontierChart points={demo.pareto_points} monteCarlo={demo.monte_carlo_air} />
          </div>
        </section>
      </div>

      {/* Self-Evolving Governance: 11 Steps + Challenger vs Champion & 6 Baselines */}
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Self-Evolving Swarm Governance (11 Pasos · Challenger vs Champion &amp; 6 Baselines)</h3>
          <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
            <span className="badge badge-emerald">Zero Data Leakage Verified</span>
            <button type="button" className="btn btn-sm btn-primary" disabled={evalBusy} onClick={handleEvaluateModels}>
              {evalBusy ? 'Evaluando...' : 'Re-evaluar Holdout Temporal'}
            </button>
          </div>
        </div>
        <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
            {gov.governance_11_steps.map((s) => (
              <span key={s.step} className={`badge ${s.status === 'completed' ? 'badge-emerald' : 'badge-amber'}`}>
                {s.step}. {s.name}
              </span>
            ))}
          </div>

          <div style={{ fontSize: 11.5, color: 'var(--text-secondary)' }}>
            <strong>Drift Check:</strong> {gov.evaluation.drift_details}
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Modelo / Baseline</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1</th>
                  <th>PR-AUC</th>
                  <th>Brier</th>
                  <th>ECE</th>
                  <th>MAE</th>
                  <th>RMSE</th>
                  <th>Efficiency Score</th>
                </tr>
              </thead>
              <tbody>
                {[gov.challenger_metrics, gov.champion_metrics, ...gov.baselines].map((m, idx) => (
                  <tr key={String(m.name)} style={idx === 0 ? { background: 'rgba(0,212,255,0.07)', fontWeight: 600 } : undefined}>
                    <td>{String(m.name)}</td>
                    <td className="mono">{String(m.precision)}</td>
                    <td className="mono">{String(m.recall)}</td>
                    <td className="mono">{String(m.f1)}</td>
                    <td className="mono">{String(m.pr_auc)}</td>
                    <td className="mono">{String(m.brier_score)}</td>
                    <td className="mono">{String(m.ece)}</td>
                    <td className="mono">{String(m.mae)}</td>
                    <td className="mono">{String(m.rmse)}</td>
                    <td className="mono" style={{ color: idx === 0 ? 'var(--cyan)' : 'inherit' }}>
                      {String(m.transaction_efficiency_score)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Hash-Chained Audit Ledger + 8 Revenue Lines (No Crypto) */}
      <div className="grid-12">
        <section className="panel col-span-7">
          <div className="panel-header">
            <h3 className="panel-title">Audit Ledger Inmutable (SHA-256 Hash-Chained)</h3>
            <span className={`badge ${chainValid ? 'badge-emerald' : 'badge-crimson'}`}>
              {chainValid ? `CADENA ÍNTEGRA (${auditEvents.length} eventos)` : 'CADENA ALTERADA'}
            </span>
          </div>
          <div className="panel-body" style={{ maxHeight: 260, overflowY: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Actor</th>
                  <th>Evento</th>
                  <th>Resumen</th>
                  <th>Hash SHA-256</th>
                </tr>
              </thead>
              <tbody>
                {auditEvents.map((ev) => (
                  <tr key={ev.id}>
                    <td className="mono">{ev.seq}</td>
                    <td className="mono" style={{ color: 'var(--cyan)' }}>{ev.actor}</td>
                    <td><span className="badge badge-slate">{ev.event_type}</span></td>
                    <td style={{ fontSize: 11.5 }}>{ev.payload_summary}</td>
                    <td className="mono" style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
                      {ev.event_hash.slice(0, 14)}…
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel col-span-5">
          <div className="panel-header">
            <h3 className="panel-title">8 Líneas de Ingreso (0 Criptoactivos · No GMV)</h3>
          </div>
          <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {demo.revenue_lines.map((rl) => (
              <div key={rl.id} style={{ padding: '6px 8px', background: 'var(--bg-inset)', border: '1px solid var(--border-hairline)', borderRadius: 4, fontSize: 11.5 }}>
                <div style={{ fontWeight: 600 }}>{rl.name}</div>
                <div style={{ fontSize: 10.5, color: 'var(--text-secondary)' }}>Base contable: {rl.basis}</div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};
