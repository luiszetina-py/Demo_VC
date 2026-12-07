import React, { useMemo, useState } from 'react';
import { Globe, Sparkles } from 'lucide-react';
import { paymexApi } from '../api/client';
import { EpistemicBadge } from '../components/EpistemicBadge';
import { AgentDAGTelemetryStream } from '../primitives/primitives/AgentDAGTelemetryStream';
import { HITLApprovalQueue } from '../primitives/primitives/HITLApprovalQueue';
import { NeuralBrain3DViewport } from '../primitives/primitives/NeuralBrain3DViewport';
import { TavilyLiveEvidenceFeed } from '../primitives/primitives/TavilyLiveEvidenceFeed';
import type { AgentNodeStatus, OverviewPayload, SwarmRunRecord } from '../types/paymex';
import type { ScreenTab } from '../components/TopNavBar';

interface OrchestratorViewProps {
  overview: OverviewPayload;
  selectedAgentId: string | null;
  onSelectAgent: (id: string | null) => void;
  intelligenceMode: 'demo' | 'live';
  onChangeMode: (mode: 'demo' | 'live') => void;
  activeLiveRun: SwarmRunRecord | null;
  onLiveRunCompleted: (run: SwarmRunRecord) => void;
  lensActive: boolean;
  reducedMotion: boolean;
  onToggleReducedMotion: () => void;
  onNavigateTab: (tab: ScreenTab) => void;
  onOpenCatalog: () => void;
  onRefresh: () => void;
}

const TEN_PHASES = [
  '1. Señal Social Autorizada',
  '2. Normalización & Deduplicación',
  '3. Intención vs Vanidad (8 Cat.)',
  '4. Resolución Entidad & Variantes',
  '5. Scoring vs Baseline',
  '6. Pronóstico 7/14/30d + Hipótesis',
  '7. Sourcing Asia & KYC (DeepAgents)',
  '8. Landed Cost MX + Pareto + MC',
  '9. Compuerta <30d + BUY/WAIT/NEG',
  '10. HITL + Tienda + Aprendizaje',
];

export const OrchestratorView: React.FC<OrchestratorViewProps> = ({
  overview,
  selectedAgentId,
  onSelectAgent,
  intelligenceMode,
  onChangeMode,
  activeLiveRun,
  onLiveRunCompleted,
  lensActive,
  reducedMotion,
  onToggleReducedMotion,
  onNavigateTab,
  onOpenCatalog,
  onRefresh,
}) => {
  const [replayStep, setReplayStep] = useState<number | null>(null);
  const [mobileSection, setMobileSection] = useState<'brain' | 'left' | 'right'>('brain');
  const [liveQueryInput, setLiveQueryInput] = useState<string>('termo acero inoxidable aislado mayoreo');
  const [liveQty, setLiveQty] = useState<number>(300);
  const [liveScanning, setLiveScanning] = useState<boolean>(false);
  const [liveScanError, setLiveScanError] = useState<string | null>(null);
  const [activeSubagentIds, setActiveSubagentIds] = useState<string[]>([
    'SUB-SUP-DISC',
    'SUB-KYC',
    'SUB-QUOTE-NORM',
    'SUB-CUSTOMS',
    'SUB-LOGISTICS',
  ]);

  const demo = overview.demo_dataset;

  const handleRunLiveTavily = async (useLlm = true) => {
    const cleanQ = liveQueryInput.trim();
    if (!cleanQ) return;
    setLiveScanning(true);
    setLiveScanError(null);
    onChangeMode('live');
    setActiveSubagentIds(['SUB-WEB-INT', 'SUB-SUP-DISC', 'SUB-KYC', 'SUB-QUOTE-NORM', 'SUB-CUSTOMS', 'SUB-LOGISTICS']);
    try {
      const res = await paymexApi.scanTrends(cleanQ, useLlm, 'live', liveQty);
      onLiveRunCompleted(res.run);
    } catch (err) {
      setLiveScanError(`Error en escaneo LIVE Tavily: ${String(err)}`);
    } finally {
      setLiveScanning(false);
    }
  };

  const dynamicNodeStatuses = useMemo(() => {
    const map: Record<string, AgentNodeStatus> = {};
    overview.agents.forEach((a, idx) => {
      if (replayStep !== null) {
        if (idx % 8 === replayStep % 8) map[a.id] = 'analyzing';
        else if (idx < (replayStep + 1) * 4) map[a.id] = 'completed';
        else map[a.id] = 'idle';
      } else {
        if (a.id === 'AG-00') map[a.id] = 'delegating';
        else if (intelligenceMode === 'live' && (a.id === 'AG-21' || a.id === 'AG-19')) map[a.id] = 'analyzing';
        else if (a.id === 'AG-31' || a.id === 'AG-22' || a.id === 'AG-27') map[a.id] = 'verifying';
        else if (a.id === 'AG-20') map[a.id] = 'critiquing';
        else if (a.id === 'AG-30' && overview.approvals.some((ap) => ap.status === 'pending'))
          map[a.id] = 'waiting_hitl';
        else if (['AG-01', 'AG-02', 'AG-12', 'AG-16', 'AG-25'].includes(a.id))
          map[a.id] = 'completed';
        else map[a.id] = 'idle';
      }
    });
    return map;
  }, [overview.agents, overview.approvals, replayStep, intelligenceMode]);

  const selectedAgent = useMemo(
    () => overview.agents.find((a) => a.id === selectedAgentId) ?? overview.agents[0],
    [overview.agents, selectedAgentId],
  );

  const activeCount = Object.values(dynamicNodeStatuses).filter((s) => s !== 'idle').length;
  const subagentDisplayList =
    intelligenceMode === 'live' && !activeSubagentIds.includes('SUB-WEB-INT')
      ? ['SUB-WEB-INT', ...activeSubagentIds]
      : activeSubagentIds;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      {/* Dual Operating Mode Switcher: DEMO Controlada vs LIVE Web Intelligence */}
      <section
        className="panel"
        style={{
          borderColor: intelligenceMode === 'live' ? 'rgba(16, 185, 129, 0.45)' : 'var(--border-strong)',
          background: intelligenceMode === 'live' ? 'rgba(16, 185, 129, 0.04)' : 'var(--bg-panel)',
        }}
      >
        <div
          className="panel-body"
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 10,
            padding: '10px 14px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <span className="kpi-label" style={{ marginRight: 4 }}>Modo Operativo:</span>
            <button
              type="button"
              id="btn-mode-demo"
              className={`btn btn-sm ${intelligenceMode === 'demo' ? 'btn-amber' : ''}`}
              onClick={() => onChangeMode('demo')}
            >
              <Sparkles size={13} />
              <span>MODO DEMO — CHAQUETA GEO 2026</span>
            </button>
            <button
              type="button"
              id="btn-mode-live"
              className={`btn btn-sm ${intelligenceMode === 'live' ? 'btn-emerald' : ''}`}
              onClick={() => onChangeMode('live')}
            >
              <Globe size={13} />
              <span>MODO LIVE WEB INTELLIGENCE · TAVILY + GROQ 120B</span>
            </button>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flex: '1 1 420px', justifyContent: 'flex-end', flexWrap: 'wrap' }}>
            <input
              id="input-live-query"
              className="input"
              style={{ maxWidth: 320, flex: '1 1 200px' }}
              aria-label="Buscar nicho o producto en tiempo real vía Tavily"
              value={liveQueryInput}
              onChange={(e) => setLiveQueryInput(e.target.value)}
              placeholder="Ej: termo acero inoxidable, lámpara solar jardín..."
            />
            <input
              type="number"
              className="input mono"
              style={{ width: 82 }}
              min={10}
              max={50000}
              value={liveQty}
              aria-label="Cantidad lote LIVE"
              onChange={(e) => setLiveQty(Math.max(10, Number(e.target.value) || 300))}
            />
            <button
              type="button"
              id="btn-run-live-tavily"
              className="btn btn-primary btn-sm"
              disabled={liveScanning}
              onClick={() => void handleRunLiveTavily(true)}
            >
              {liveScanning ? 'Investigando Web (Tavily + Groq 120B)...' : 'Investigar en Vivo (Tavily + DeepAgents)'}
            </button>
          </div>
        </div>
        {liveScanError && (
          <div style={{ padding: '0 14px 10px', color: '#FCA5A5', fontSize: 11.5 }}>{liveScanError}</div>
        )}
      </section>

      {/* Mobile switcher shown strictly under <= 1240px via CSS (no inline display override) */}
      <div style={{ gap: 6, flexWrap: 'wrap' }} className="mobile-only-helper">
        <button type="button" className={`btn btn-sm ${mobileSection === 'brain' ? 'btn-primary' : ''}`} onClick={() => setMobileSection('brain')}>
          Cerebro 3D
        </button>
        <button type="button" className={`btn btn-sm ${mobileSection === 'left' ? 'btn-primary' : ''}`} onClick={() => setMobileSection('left')}>
          Estado &amp; Ficha Agente
        </button>
        <button type="button" className={`btn btn-sm ${mobileSection === 'right' ? 'btn-primary' : ''}`} onClick={() => setMobileSection('right')}>
          Pipeline 10 Fases &amp; Top
        </button>
      </div>

      {/* Main 3-Column Fused 3D Brain + Orchestration Cockpit */}
      <div className="orchestrator-grid">
        {/* LEFT PANEL: State, Active Agents/33, Selected Agent Detail Card, Logs */}
        <aside className="panel" style={mobileSection === 'right' ? { opacity: 0.95 } : undefined}>
          <div className="panel-header">
            <h2 className="panel-title">Estado &amp; Ficha de Agente</h2>
            <button type="button" className="btn btn-sm" onClick={onOpenCatalog}>
              Ver 33/33
            </button>
          </div>
          <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div className="kpi-strip">
              <div className="kpi-box">
                <div className="kpi-label">Agentes Activos</div>
                <div className="kpi-value" style={{ color: 'var(--cyan)' }}>{activeCount} / 33</div>
              </div>
              <div className="kpi-box">
                <div className="kpi-label">Deep Subagents</div>
                <div className="kpi-value" style={{ color: 'var(--magenta)' }}>{subagentDisplayList.length} / 13</div>
              </div>
            </div>

            {/* Selected Agent Complete Detail Card */}
            {selectedAgent && (
              <div
                id="selected-agent-detail-card"
                style={{
                  padding: 10,
                  background: 'var(--bg-inset)',
                  border: '1px solid rgba(0,212,255,0.35)',
                  borderRadius: 6,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 6,
                  fontSize: 11.5,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span className="mono" style={{ color: 'var(--cyan)', fontWeight: 700 }}>
                    {selectedAgent.id} · {selectedAgent.role_type}
                  </span>
                  <span className="badge badge-cyan">{dynamicNodeStatuses[selectedAgent.id] ?? selectedAgent.status}</span>
                </div>
                <div style={{ fontWeight: 700, fontSize: 12.5 }}>{selectedAgent.name}</div>
                <div style={{ color: 'var(--text-secondary)' }}>{selectedAgent.purpose}</div>
                <div>
                  <strong>Entradas:</strong> <span className="mono">{selectedAgent.inputs.join(' · ')}</span>
                </div>
                <div>
                  <strong>Salidas:</strong> <span className="mono">{selectedAgent.outputs.join(' · ')}</span>
                </div>
                <div>
                  <strong>Previos → Siguientes:</strong>{' '}
                  <span className="mono">
                    [{selectedAgent.upstream.join(', ')}] → [{selectedAgent.downstream.join(', ')}]
                  </span>
                </div>
                <div>
                  <strong>Permisos:</strong>{' '}
                  <span className="mono" style={{ color: 'var(--emerald)' }}>
                    {selectedAgent.permissions.join(', ')}
                  </span>
                </div>
                <div style={{ color: '#FCD34D', fontSize: 11 }}>
                  <strong>Política:</strong> {selectedAgent.policy}
                </div>
                <div className="mono" style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
                  Motor: {selectedAgent.model_binding} · Latencia est: {selectedAgent.avg_latency_ms}ms
                </div>
              </div>
            )}

            {/* Quick Node Selector */}
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>Acceso rápido de nodos:</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                {['AG-00', 'AG-01', 'AG-12', 'AG-16', 'AG-19', 'AG-21', 'AG-25', 'AG-27', 'AG-30', 'AG-31', 'AG-32'].map((id) => (
                  <button
                    key={id}
                    type="button"
                    className={`btn btn-sm ${selectedAgent?.id === id ? 'btn-primary' : ''}`}
                    onClick={() => onSelectAgent(id)}
                  >
                    {id}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </aside>

        {/* CENTER: REAL 3D NEURAL BRAIN */}
        <section className="panel">
          <div className="panel-header">
            <h1 className="panel-title" style={{ margin: 0 }}>
              PAY MEX · Living Neural Brain 3D (33 Agentes + {intelligenceMode === 'live' ? 'Tavily Subagent' : 'Deep Agents'})
            </h1>
            <EpistemicBadge
              label={intelligenceMode === 'live' ? 'HECHO OBSERVADO' : 'SIMULACIÓN / DEMO'}
              source={intelligenceMode === 'live' ? 'Three.js WebGL + Tavily + Groq 120B' : 'Three.js WebGL + LangGraph Telemetry'}
              lensActive={lensActive}
            />
          </div>
          <div className="panel-body">
            <NeuralBrain3DViewport
              agents={overview.agents}
              edges={overview.edges}
              ephemeralSubagents={overview.ephemeral_subagent_templates}
              activeSubagentIds={subagentDisplayList}
              nodeStatuses={dynamicNodeStatuses}
              selectedAgentId={selectedAgentId}
              onSelectAgent={onSelectAgent}
              reducedMotion={reducedMotion}
              onToggleReducedMotion={onToggleReducedMotion}
              replayStepIndex={replayStep}
              onTriggerReplay={() => setReplayStep((s) => (s === null ? 0 : (s + 1) % 8))}
              height={470}
            />
          </div>
        </section>

        {/* RIGHT PANEL: 10-Phase Pipeline, Metrics, Top Influencers, Trending Product */}
        <aside className="panel">
          <div className="panel-header">
            <h2 className="panel-title">Pipeline 10 Fases &amp; Oportunidad</h2>
            <span className="badge badge-cyan">{demo.policy_air.action}</span>
          </div>
          <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              {TEN_PHASES.map((ph, idx) => (
                <div
                  key={ph}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    padding: '4px 7px',
                    borderRadius: 4,
                    background: 'var(--bg-inset)',
                    border: '1px solid var(--border-hairline)',
                    fontSize: 11,
                  }}
                >
                  <span>{ph}</span>
                  <span className={`badge ${idx < 9 ? 'badge-emerald' : 'badge-amber'}`}>
                    {idx < 9 ? 'OK' : 'HITL'}
                  </span>
                </div>
              ))}
            </div>

            {/* Product Highlight: LIVE vs Chaqueta Geo 2026 DEMO */}
            <div className="kpi-box" style={{ borderColor: intelligenceMode === 'live' ? 'rgba(16,185,129,0.45)' : 'rgba(0,212,255,0.35)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <strong style={{ fontSize: 12.5 }}>
                  {intelligenceMode === 'live' && (activeLiveRun ?? overview.recent_runs.find((r) => r.mode === 'live'))
                    ? `LIVE: ${(activeLiveRun ?? overview.recent_runs.find((r) => r.mode === 'live'))?.live_query ?? 'Web Discovery'}`
                    : demo.product.name}
                </strong>
                <span className={`badge ${intelligenceMode === 'live' ? 'badge-emerald' : 'badge-amber'}`}>
                  {intelligenceMode === 'live' ? 'LIVE TAVILY' : 'DEMO'}
                </span>
              </div>
              {intelligenceMode === 'live' && (activeLiveRun?.final_report?.live_dossier ?? overview.recent_runs.find((r) => r.mode === 'live')?.final_report?.live_dossier) ? (
                <>
                  <div className="mono" style={{ fontSize: 11, marginTop: 4 }}>
                    URLs Web: {(activeLiveRun?.final_report?.live_dossier ?? overview.recent_runs.find((r) => r.mode === 'live')?.final_report?.live_dossier)?.evidences.length} · ventas no verificadas
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 2 }}>
                    Landed Est.: ${(activeLiveRun?.final_report?.live_dossier ?? overview.recent_runs.find((r) => r.mode === 'live')?.final_report?.live_dossier)?.landed_cost.unit_landed_cost_mxn.toFixed(2)} MXN/u · &lt;30d: por confirmar
                  </div>
                </>
              ) : (
                <>
                  <div className="mono" style={{ fontSize: 11, marginTop: 4 }}>
                    Momentum: {demo.trend_score.trend_momentum_score}/100 · Opp: {demo.trend_score.product_opportunity_score}/100
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 2 }}>
                    Landed Aéreo: ${demo.landed_cost_air.unit_landed_cost_mxn.toFixed(2)} MXN/u (Margen {demo.landed_cost_air.net_margin_pct.toFixed(1)}%)
                  </div>
                </>
              )}
              <div style={{ display: 'flex', gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
                <button type="button" className="btn btn-sm btn-primary" onClick={() => onNavigateTab('product')}>
                  Ver Inteligencia &amp; What-If
                </button>
                <button type="button" className="btn btn-sm" onClick={() => onNavigateTab('radar')}>
                  Radar 32 Estados
                </button>
              </div>
            </div>

            {/* Top Creators Preview */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                <span style={{ fontSize: 11, fontWeight: 600 }}>Top Influencers (Intención &gt; Seguidores)</span>
                <button type="button" className="btn btn-sm" onClick={() => onNavigateTab('influencers')}>
                  Ver panel
                </button>
              </div>
              {demo.creators.slice(0, 2).map((c) => (
                <div key={c.id} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, padding: '4px 0', borderBottom: '1px solid var(--border-hairline)' }}>
                  <span className="mono" style={{ color: 'var(--cyan)' }}>{c.handle} ({c.state_code})</span>
                  <span className="mono">{(c.purchase_intent_comment_ratio * 100).toFixed(0)}% int. · Q:{c.creator_quality_score}</span>
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>

      {/* LIVE WEB INTELLIGENCE DOSSIER (Shown prominently when LIVE mode is active or run exists) */}
      {(intelligenceMode === 'live' || activeLiveRun) && (
        <section className="panel" style={{ borderColor: 'rgba(16, 185, 129, 0.45)' }}>
          <div className="panel-header">
            <h2 className="panel-title">Dossier LIVE Web Intelligence · Tavily Search API + Groq 120B + Determinismo MX</h2>
            <span className="badge badge-emerald">Invariante #11: Separación Estricta LIVE vs DEMO</span>
          </div>
          <div className="panel-body">
            <TavilyLiveEvidenceFeed
              recentRuns={overview.recent_runs}
              activeLiveRun={activeLiveRun}
              lensActive={lensActive}
            />
          </div>
        </section>
      )}

      {/* BOTTOM STRIP: Live LangGraph DAG + Deep Agents Telemetry + HITL + Connectors Matrix */}
      <div className="grid-12">
        <section className="panel col-span-6">
          <div className="panel-header">
            <h3 className="panel-title">Orquestación LangGraph + Deep Agents en Vivo</h3>
            <span className="badge badge-cyan">Groq openai/gpt-oss-120b</span>
          </div>
          <div className="panel-body">
            <AgentDAGTelemetryStream
              recentRuns={overview.recent_runs}
              mode={intelligenceMode}
              onRunTriggered={(_id, run) => {
                if (run?.mode === 'live') {
                  onLiveRunCompleted(run);
                } else {
                  setActiveSubagentIds(['SUB-SUP-DISC', 'SUB-KYC', 'SUB-QUOTE-NORM', 'SUB-CUSTOMS', 'SUB-LOGISTICS', 'SUB-EVIDENCE']);
                  onRefresh();
                }
              }}
              onReplayStepChange={(s) => setReplayStep(s)}
            />
          </div>
        </section>

        <section className="panel col-span-6">
          <div className="panel-header">
            <h3 className="panel-title">Aprobaciones HITL &amp; Estado Honesto de Conectores</h3>
            <span className="badge badge-emerald">Audit Chain: {overview.audit_chain_status.valid ? 'ÍNTEGRA' : 'ALERTA'}</span>
          </div>
          <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <HITLApprovalQueue approvals={overview.approvals.slice(0, 2)} onUpdated={onRefresh} />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
              {overview.connectors.slice(0, 8).map((c) => (
                <span
                  key={c.id}
                  className={`badge ${c.status === 'CONECTADA' ? 'badge-emerald' : c.status === 'DEMO' ? 'badge-amber' : 'badge-slate'}`}
                  title={c.tos_compliance}
                >
                  {c.name.split('(')[0].trim()}: {c.status}
                </span>
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
};
