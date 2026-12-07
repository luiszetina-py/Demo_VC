import React, { useState } from 'react';
import { paymexApi } from '../../api/client';

import type { SwarmRunRecord } from '../../types/paymex';

interface AgentDAGTelemetryStreamProps {
  recentRuns: SwarmRunRecord[];
  mode?: 'demo' | 'live';
  onRunTriggered?: (newRunId: string, run?: SwarmRunRecord) => void;
  onReplayStepChange?: (stepIdx: number | null) => void;
}

export const AgentDAGTelemetryStream: React.FC<AgentDAGTelemetryStreamProps> = ({
  recentRuns,
  mode = 'demo',
  onRunTriggered,
  onReplayStepChange,
}) => {
  const [query, setQuery] = useState<string>(
    mode === 'live' ? 'termo acero inoxidable aislado mayoreo' : 'Chaqueta Geo 2026',
  );
  const [running, setRunning] = useState<boolean>(false);
  const [liveEvents, setLiveEvents] = useState<Array<Record<string, unknown>>>([]);
  const [activeRunId, setActiveRunId] = useState<string | null>(recentRuns[0]?.id ?? null);
  const [scrubberStep, setScrubberStep] = useState<number>(0);

  const currentRun = recentRuns.find((r) => r.id === activeRunId) ?? recentRuns[0];
  const steps = currentRun?.steps ?? [];
  const displayedEvents =
    liveEvents.length > 0 ? liveEvents : (currentRun?.telemetry_events ?? []).slice(0, 12);

  const handleTriggerScan = async (useLlm: boolean, runMode: 'demo' | 'live' = mode) => {
    setRunning(true);
    setLiveEvents([]);
    try {
      const res = await paymexApi.scanTrends(query, useLlm, runMode, 300);
      setActiveRunId(res.run_id);
      if (res.run?.telemetry_events) {
        setLiveEvents(res.run.telemetry_events);
      }
      onRunTriggered?.(res.run_id, res.run);
    } finally {
      setRunning(false);
    }
  };

  const maxStep = Math.max(0, steps.length - 1);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
        <input
          className="input"
          style={{ flex: 1, minWidth: 160 }}
          aria-label="Objetivo DAG LangGraph"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button
          type="button"
          className="btn btn-primary btn-sm"
          disabled={running}
          onClick={() => handleTriggerScan(true, mode)}
        >
          {running
            ? 'Orquestando Groq + DeepAgents...'
            : mode === 'live'
              ? 'Ejecutar DAG LIVE (Tavily + 120B)'
              : 'Ejecutar DAG (Groq gpt-oss-120b)'}
        </button>
        <button
          type="button"
          className="btn btn-sm"
          disabled={running}
          onClick={() => handleTriggerScan(false, mode)}
        >
          Corrida Rápida Determinista
        </button>
      </div>

      {/* DAG Stage Visual Flow */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(110px, 1fr))',
          gap: 6,
          padding: 8,
          background: 'var(--bg-inset)',
          border: '1px solid var(--border-hairline)',
          borderRadius: 6,
        }}
      >
        {[
          { k: 'PlannerNode', sub: 'AG-00 · T=0.2' },
          { k: 'JITCompiler', sub: 'Pareto/MC' },
          { k: 'Send() Paralelo', sub: '3 ramas DAG' },
          { k: 'DeepAgents', sub: 'Subagentes' },
          { k: 'Verifier', sub: 'AG-31 · T=0.0' },
          { k: 'Critic', sub: 'AG-20 Adverso' },
          { k: 'HITL Gate', sub: 'interrupt()' },
          { k: 'Generator', sub: 'AG-19 Tesis' },
        ].map((stage, idx) => (
          <div
            key={stage.k}
            style={{
              padding: '5px 7px',
              borderRadius: 4,
              background: idx <= scrubberStep ? 'rgba(0, 212, 255, 0.10)' : 'var(--bg-elevated)',
              border: idx === scrubberStep ? '1px solid var(--cyan)' : '1px solid var(--border-hairline)',
            }}
          >
            <div className="mono" style={{ fontSize: 10, color: 'var(--cyan)', fontWeight: 700 }}>{stage.k}</div>
            <div style={{ fontSize: 10.5, color: 'var(--text-secondary)' }}>{stage.sub}</div>
          </div>
        ))}
      </div>

      {/* Time-Travel Audit Scrubber */}
      {steps.length > 0 && (
        <div
          style={{
            padding: 8,
            background: 'var(--bg-inset)',
            border: '1px solid var(--border-hairline)',
            borderRadius: 4,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, marginBottom: 4 }}>
            <span className="mono" style={{ color: 'var(--cyan)' }}>
              Time-Travel Audit Scrubber · Paso {scrubberStep + 1} / {steps.length}
            </span>
            <span className="mono" style={{ color: 'var(--text-muted)' }}>
              Run {currentRun?.id} · {currentRun?.total_latency_ms}ms · {currentRun?.total_tokens} tok
            </span>
          </div>
          <input
            type="range"
            min={0}
            max={maxStep}
            value={Math.min(scrubberStep, maxStep)}
            style={{ width: '100%' }}
            onChange={(e) => {
              const v = Number(e.target.value);
              setScrubberStep(v);
              onReplayStepChange?.(v);
            }}
          />
          {steps[scrubberStep] && (
            <div style={{ fontSize: 11.5, marginTop: 4 }}>
              <strong className="mono">{String(steps[scrubberStep].node)}:</strong>{' '}
              {String(steps[scrubberStep].summary)} ({String(steps[scrubberStep].latency_ms)} ms)
            </div>
          )}
        </div>
      )}

      {/* Telemetry Stream Feed */}
      <div style={{ maxHeight: 165, overflowY: 'auto', border: '1px solid var(--border-hairline)', borderRadius: 4, padding: 8, background: 'var(--bg-inset)' }}>
        <div style={{ fontSize: 10.5, color: 'var(--text-muted)', marginBottom: 4 }}>
          Telemetría LangGraph + Deep Agents (SSE / Replay)
        </div>
        {displayedEvents.length === 0 ? (
          <div style={{ fontSize: 11.5, color: 'var(--text-secondary)' }}>
            En espera de corrida DAG. Pulsa &quot;Ejecutar DAG&quot; para observar pulsos en tiempo real.
          </div>
        ) : (
          displayedEvents.slice(0, 14).map((ev, i) => (
            <div key={String(ev.id ?? i)} className="mono" style={{ fontSize: 10.5, padding: '2px 0', borderBottom: '1px solid rgba(148,163,184,0.06)' }}>
              <span style={{ color: 'var(--cyan)' }}>[{String(ev.event_type)}]</span>{' '}
              <span>{String(ev.agent_id ?? ev.subagent_id ?? ev.source ?? '')}</span>{' '}
              <span style={{ color: 'var(--text-secondary)' }}>{String(ev.task ?? ev.name ?? ev.status ?? '')}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
