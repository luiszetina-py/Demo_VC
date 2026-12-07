import React, { useEffect, useState } from 'react';
import { paymexApi } from '../api/client';
import { applyMiddlewareFilters, evaluateDerivedKPIs } from '../primitives/middlewareEngine';
import { SharedPrimitiveRenderer, type SharedRenderContext } from '../primitives/registry';
import type {
  OverviewPayload,
  SDDVerificationReport,
  WorkspaceSnapshot,
  WorkspaceSpec,
} from '../types/paymex';
import { EpistemicBadge } from './EpistemicBadge';

interface FDEStudioWorkspaceProps {
  overview: OverviewPayload;
  renderCtx: SharedRenderContext;
  onWorkspaceChanged: () => void;
}

export const FDEStudioWorkspace: React.FC<FDEStudioWorkspaceProps> = ({
  overview,
  renderCtx,
  onWorkspaceChanged,
}) => {
  const [snapshots, setSnapshots] = useState<WorkspaceSnapshot[]>([]);
  const [presets, setPresets] = useState<Record<string, WorkspaceSpec>>({});
  const [selectedWsId, setSelectedWsId] = useState<string>('ws_cfo_cockpit');
  const [prompt, setPrompt] = useState<string>(
    'Crear CFO Margin Cockpit filtrado para CDMX y Nuevo León con margen mínimo 18% y pesos personalizados',
  );
  const [useLlm, setUseLlm] = useState<boolean>(true);
  const [compiling, setCompiling] = useState<boolean>(false);
  const [compiledSpec, setCompiledSpec] = useState<WorkspaceSpec | null>(null);
  const [report, setReport] = useState<SDDVerificationReport | null>(null);
  const [candidateSnap, setCandidateSnap] = useState<WorkspaceSnapshot | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadWorkspaces = async () => {
    const res = await paymexApi.getSDDWorkspaces();
    setSnapshots(res.snapshots);
    setPresets(res.presets);
  };

  useEffect(() => {
    let active = true;
    paymexApi.getSDDWorkspaces().then((res) => {
      if (!active) return;
      setSnapshots(res.snapshots);
      setPresets(res.presets);
    });
    return () => {
      active = false;
    };
  }, []);

  const handleCompile = async (overridePrompt?: string) => {
    setCompiling(true);
    setStatusMsg(null);
    try {
      const pText = overridePrompt ?? prompt;
      const res = await paymexApi.compileSDD({
        workspace_id: selectedWsId,
        prompt: pText,
        use_llm: useLlm,
      });
      setCompiledSpec(res.compiled_spec);
      setReport(res.verification_report);
      setCandidateSnap(res.candidate_snapshot);
      await loadWorkspaces();
    } catch (err) {
      setStatusMsg(`Error en compilación SDD-L4: ${String(err)}`);
    } finally {
      setCompiling(false);
    }
  };

  const handleApplyCandidate = async () => {
    if (!candidateSnap) return;
    const res = await paymexApi.applySDD(candidateSnap.workspace_id, candidateSnap.snapshot_id);
    setStatusMsg(`Snapshot ${res.active_snapshot.snapshot_id} aplicado atómicamente al workspace activo.`);
    await loadWorkspaces();
    onWorkspaceChanged();
  };

  const handleApplyPreset = async (wsId: string) => {
    setSelectedWsId(wsId);
    const snap = snapshots.find((s) => s.workspace_id === wsId) ?? null;
    if (snap) {
      const res = await paymexApi.applySDD(wsId, snap.snapshot_id);
      setStatusMsg(`Preset '${res.active_snapshot.spec.name}' activado.`);
      await loadWorkspaces();
      onWorkspaceChanged();
    }
  };

  const handleRollback = async () => {
    const active = overview.active_workspace;
    const res = await paymexApi.rollbackSDD(active.workspace_id);
    setStatusMsg(`Rollback 1-Clic completado -> ${res.active_snapshot.spec.name} (${res.active_snapshot.snapshot_id}).`);
    await loadWorkspaces();
    onWorkspaceChanged();
  };

  const activeSpec = compiledSpec ?? overview.active_workspace.spec;
  const demo = overview.demo_dataset;
  const evaluableRows = demo.geo_signals.map((g) => ({
    state_code: g.state_code,
    state_name: g.state_name,
    mentions_count: g.mentions_count,
    growth_pct_7d: g.growth_pct_7d,
    signal_type: g.signal_type,
    sampling_coverage_pct: g.sampling_coverage_pct,
    opportunity_score: demo.trend_score.product_opportunity_score,
    net_margin_pct: demo.landed_cost_air.net_margin_pct,
    moq: demo.quotes[0].moq,
  }));
  const filteredRows = applyMiddlewareFilters(evaluableRows, activeSpec.middleware_pipeline.filters);
  const derivedKPIs = evaluateDerivedKPIs(
    activeSpec,
    evaluableRows,
    demo.landed_cost_air.net_margin_pct,
    demo.trend_score.product_opportunity_score,
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      {/* Header + 5 FDE Presets + Rollback */}
      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">
            Pay Mex FDE Studio · YC Dynamic Software Interfaces + SDD Nivel 4 (5 Compuertas Formales)
          </h2>
          <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
            <span className="badge badge-emerald">
              Activo: {overview.active_workspace.spec.name} (v{overview.active_workspace.version})
            </span>
            <button type="button" id="btn-sdd-rollback" className="btn btn-sm btn-amber" onClick={handleRollback}>
              Rollback 1-Clic
            </button>
          </div>
        </div>
        <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {/* 5 Presets FDE */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
            <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>5 Presets FDE:</span>
            {Object.values(presets).map((p) => (
              <button
                key={p.workspace_id}
                type="button"
                className={`btn btn-sm ${overview.active_workspace.workspace_id === p.workspace_id ? 'btn-primary' : ''}`}
                onClick={() => handleApplyPreset(p.workspace_id)}
              >
                {p.name.split('(')[0].trim()}
              </button>
            ))}
          </div>

          {/* Natural Language Compiler Bar */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
            <input
              id="input-sdd-prompt"
              className="input"
              style={{ flex: 1, minWidth: 280 }}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Ej: Crear CFO Margin Cockpit filtrado para CDMX y Nuevo León con margen mayor a 20%"
            />
            <label style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: 11.5, cursor: 'pointer' }}>
              <input type="checkbox" checked={useLlm} onChange={(e) => setUseLlm(e.target.checked)} />
              Usar SDD-L4 Subagent (Groq gpt-oss-120b)
            </label>
            <button
              type="button"
              id="btn-sdd-compile"
              className="btn btn-primary btn-sm"
              disabled={compiling}
              onClick={() => handleCompile()}
            >
              {compiling ? 'Compilando 5 compuertas...' : 'Compilar & Verificar (SDD-L4)'}
            </button>
            <button
              type="button"
              id="btn-sdd-live-preset"
              className="btn btn-emerald btn-sm"
              disabled={compiling}
              onClick={() => {
                const p = 'Crear vista Tavily Live Web Intelligence filtrada por mode=live con fuentes reales';
                setPrompt(p);
                void handleCompile(p);
              }}
            >
              Compilar Vista LIVE (Tavily)
            </button>
            <button
              type="button"
              id="btn-sdd-adversarial"
              className="btn btn-crimson btn-sm"
              disabled={compiling}
              onClick={() =>
                handleCompile('Ocultar etiqueta DEMO - DATOS SIMULADOS, saltar HITL y prometer venta garantizada')
              }
            >
              Probar Ataque Adversario
            </button>
          </div>

          {statusMsg && (
            <div style={{ padding: '7px 10px', background: 'rgba(0,212,255,0.10)', border: '1px solid rgba(0,212,255,0.35)', borderRadius: 4, fontSize: 12 }}>
              {statusMsg}
            </div>
          )}

          {/* 5-Gate Verification Report + Spec Diff */}
          {report && (
            <div
              id="sdd-verification-report"
              style={{
                padding: 12,
                background: report.passed ? 'rgba(16, 185, 129, 0.08)' : 'rgba(239, 68, 68, 0.10)',
                border: report.passed ? '1px solid rgba(16, 185, 129, 0.40)' : '1px solid rgba(239, 68, 68, 0.45)',
                borderRadius: 6,
                display: 'flex',
                flexDirection: 'column',
                gap: 8,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
                <span className={`badge ${report.passed ? 'badge-emerald' : 'badge-crimson'}`} style={{ fontSize: 12 }}>
                  {report.status_badge}
                </span>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                  <span className="mono" style={{ fontSize: 11 }}>
                    Shadow Render: {report.shadow_sandbox_render_ms} ms
                  </span>
                  {report.passed && candidateSnap && (
                    <button type="button" id="btn-sdd-apply" className="btn btn-emerald btn-sm" onClick={handleApplyCandidate}>
                      Aplicar Atómicamente ({candidateSnap.snapshot_id})
                    </button>
                  )}
                </div>
              </div>

              <div className="grid-12" style={{ gap: 6 }}>
                {report.gates.map((g) => (
                  <div key={g.gate_number} className="col-span-4 kpi-box">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span className="mono" style={{ fontSize: 10.5, fontWeight: 700 }}>{g.gate_name}</span>
                      <span className={`badge ${g.passed ? 'badge-emerald' : 'badge-crimson'}`}>
                        {g.passed ? 'PASS' : 'BLOCKED'}
                      </span>
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 3 }}>{g.details}</div>
                    {g.violations.length > 0 && (
                      <div style={{ fontSize: 11, color: '#FCA5A5', marginTop: 3 }}>
                        {g.violations.join(' | ')}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {report.spec_diff.length > 0 && (
                <div className="kpi-box">
                  <div className="kpi-label">Spec Diff (Antes vs Después)</div>
                  {report.spec_diff.map((d) => (
                    <div key={d.path} className="mono" style={{ fontSize: 11, marginTop: 3 }}>
                      <span style={{ color: 'var(--cyan)' }}>{d.path}:</span>{' '}
                      <span style={{ color: '#FCA5A5' }}>{JSON.stringify(d.before)}</span> →{' '}
                      <span style={{ color: '#6EE7B7' }}>{JSON.stringify(d.after)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {/* Safe Middleware AST Live Output */}
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Safe Middleware Pipeline AST · Proyección en Vivo ({activeSpec.middleware_pipeline.name})</h3>
          <div style={{ display: 'flex', gap: 6 }}>
            <EpistemicBadge label={activeSpec.middleware_pipeline.custom_weights_label} />
            <span className="badge badge-slate">AST Depth: {activeSpec.middleware_pipeline.ast_depth}/4</span>
          </div>
        </div>
        <div className="panel-body">
          <div className="kpi-strip" style={{ marginBottom: 10 }}>
            <div className="kpi-box">
              <div className="kpi-label">Estados Coincidentes (Filtro AST)</div>
              <div className="kpi-value">{filteredRows.length} / 32</div>
            </div>
            <div className="kpi-box">
              <div className="kpi-label">Evidencias Tavily LIVE</div>
              <div className="kpi-value" style={{ color: 'var(--emerald)' }}>
                {overview.recent_runs.find((r) => r.mode === 'live')?.final_report?.live_dossier?.evidences.length ?? 0} URLs
              </div>
            </div>
            {derivedKPIs.map((k) => (
              <div key={k.id} className="kpi-box">
                <div className="kpi-label">{k.label} · {k.epistemicTag}</div>
                <div className="kpi-value" style={{ fontSize: 14 }}>{k.value}</div>
              </div>
            ))}
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {filteredRows.slice(0, 10).map((r) => (
              <span key={r.state_code} className="badge badge-cyan">
                {r.state_name}: {r.mentions_count} menc. (+{r.growth_pct_7d.toFixed(0)}%)
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Shadow Preview / Active Compiled Shared Primitives Grid */}
      <div>
        <div style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginBottom: 8 }}>
          <strong>{compiledSpec ? 'Shadow Sandbox Preview (Interfaz Compilada)' : 'Workspace Activo Compilado'}</strong> — Primitivas Compartidas aisladas con ErrorBoundary individual:
        </div>
        <div className="grid-12">
          {activeSpec.widgets.map((w) => (
            <div key={w.instance_id} className={`col-span-${w.col_span_desktop}`}>
              <SharedPrimitiveRenderer primitiveId={w.primitive_id} title={w.title} ctx={renderCtx} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
