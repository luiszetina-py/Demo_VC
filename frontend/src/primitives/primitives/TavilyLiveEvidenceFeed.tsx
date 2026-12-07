import React from 'react';
import { ExternalLink, Globe, ShieldAlert, Truck } from 'lucide-react';
import { EpistemicBadge } from '../../components/EpistemicBadge';
import type { LiveDossier, LiveEvidenceItem, MiddlewareFilterRule, SwarmRunRecord } from '../../types/paymex';
import { applyLiveEvidenceFilters } from '../middlewareEngine';

interface TavilyLiveEvidenceFeedProps {
  recentRuns: SwarmRunRecord[];
  activeLiveRun?: SwarmRunRecord | null;
  filters?: MiddlewareFilterRule[];
  lensActive?: boolean;
}

export const TavilyLiveEvidenceFeed: React.FC<TavilyLiveEvidenceFeedProps> = ({
  recentRuns,
  activeLiveRun,
  filters = [],
  lensActive = false,
}) => {
  const liveRun =
    activeLiveRun ??
    recentRuns.find((r) => r.mode === 'live' && r.final_report?.live_dossier) ??
    null;
  const dossier: LiveDossier | undefined = liveRun?.final_report?.live_dossier;

  if (!liveRun || !dossier) {
    return (
      <div
        style={{
          padding: 14,
          background: 'var(--bg-inset)',
          border: '1px dashed rgba(0,212,255,0.35)',
          borderRadius: 6,
          fontSize: 12,
          color: 'var(--text-secondary)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4, color: 'var(--cyan)', fontWeight: 600 }}>
          <Globe size={14} />
          <span>Sin escaneo LIVE WEB INTELLIGENCE en esta sesión todavía</span>
        </div>
        Activa <strong>MODO LIVE WEB INTELLIGENCE (Tavily + Groq 120B)</strong> en el Orquestador y ejecuta una búsqueda real de producto o nicho para visualizar URLs verificables, proveedores candidatos KYC pendiente y Landed Cost preliminar.
      </div>
    );
  }

  const evidences: LiveEvidenceItem[] = applyLiveEvidenceFilters(dossier.evidences ?? [], filters);
  const lc = dossier.landed_cost;
  const deliv = dossier.delivery_estimate;
  const pol = dossier.policy_recommendation;

  return (
    <div id="live-tavily-dossier" style={{ display: 'flex', flexDirection: 'column', gap: 12, scrollMarginTop: 112 }}>
      {/* Live Mode Epistemic Warning Banner */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 8,
          padding: '8px 10px',
          background: 'rgba(16, 185, 129, 0.10)',
          border: '1px solid rgba(16, 185, 129, 0.40)',
          borderRadius: 6,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <span className="badge badge-emerald">LIVE WEB INTELLIGENCE · TAVILY + GROQ 120B</span>
          <span style={{ fontWeight: 700, fontSize: 12.5 }}>Consulta: &quot;{dossier.query}&quot;</span>
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          <span className="badge badge-amber">{dossier.ventas_status}</span>
          <span className="badge badge-cyan">
            Tavily calls: {dossier.tavily_calls_used}/{dossier.max_calls_per_run}
          </span>
        </div>
      </div>

      {/* Groq Synthesis + Contradiction */}
      {liveRun.final_report?.insight && (
        <div
          style={{
            padding: 10,
            background: 'var(--bg-inset)',
            border: '1px solid var(--border-hairline)',
            borderRadius: 6,
            display: 'flex',
            flexDirection: 'column',
            gap: 6,
            fontSize: 12,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
            <strong style={{ color: 'var(--cyan)' }}>Síntesis Cognitiva (Groq openai/gpt-oss-120b sobre evidencia Tavily)</strong>
            <EpistemicBadge label="INFERENCIA" source="AG-19 / Groq 120B" lensActive={lensActive} />
          </div>
          <div>{liveRun.final_report.insight.executive_summary}</div>
          <div style={{ color: '#FCD34D', fontSize: 11.5 }}>
            <strong>Contradicción / Límite epistémico:</strong> {liveRun.final_report.insight.key_contradiction}
          </div>
          <div style={{ color: '#6EE7B7', fontSize: 11.5 }}>
            <strong>Siguiente paso (HITL):</strong> {liveRun.final_report.insight.recommended_next_step}
          </div>
        </div>
      )}

      {/* Deterministic Preliminary Financial + Delivery Gate Summary */}
      <div className="kpi-strip">
        <div className="kpi-box">
          <div className="kpi-label">Landed Cost Est. ({dossier.assumptions.quantity} u)</div>
          <div className="kpi-value" style={{ color: 'var(--cyan)' }}>
            ${lc.unit_landed_cost_mxn.toFixed(2)} MXN/u
          </div>
          <div style={{ fontSize: 10.5, color: 'var(--text-muted)', marginTop: 2 }}>
            ESTIMACIÓN DEL MODELO · FX {dossier.assumptions.fx_rate_usd_mxn}
          </div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Margen Neto Preliminar</div>
          <div className="kpi-value" style={{ color: lc.net_margin_pct > 15 ? 'var(--emerald)' : 'var(--amber)' }}>
            {lc.net_margin_pct.toFixed(1)}%
          </div>
          <div style={{ fontSize: 10.5, color: 'var(--text-muted)', marginTop: 2 }}>
            {dossier.tariff_status}
          </div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Compuerta &lt;30 Días</div>
          <div className="kpi-value" style={{ color: 'var(--amber)', fontSize: 14 }}>
            <Truck size={13} style={{ verticalAlign: 'middle', marginRight: 4 }} />
            {deliv.confirmation_status.toUpperCase()} ({deliv.total_days_min}–{deliv.total_days_max}d)
          </div>
          <div style={{ fontSize: 10.5, color: 'var(--text-muted)', marginTop: 2 }}>
            Bloqueado hasta 6 evidencias vigentes
          </div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Decisión Policy Manager</div>
          <div className="kpi-value" style={{ color: '#FCA5A5', fontSize: 14 }}>
            <ShieldAlert size={13} style={{ verticalAlign: 'middle', marginRight: 4 }} />
            {pol.action}
          </div>
          <div style={{ fontSize: 10.5, color: 'var(--text-muted)', marginTop: 2 }}>
            KYC pendiente · Prohibido auto-comprar
          </div>
        </div>
      </div>

      {/* Discovered Public Suppliers (KYC Pending Mandatory) */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
          <strong style={{ fontSize: 12 }}>
            Proveedores Públicos Identificados ({dossier.suppliers_discovered.length})
          </strong>
          <EpistemicBadge label="HECHO OBSERVADO" source="TAVILY_SEARCH_API" lensActive={lensActive} />
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 8 }}>
          {dossier.suppliers_discovered.map((sup, i) => (
            <div
              key={`${sup.url}-${i}`}
              style={{
                padding: 8,
                background: 'var(--bg-inset)',
                border: '1px solid rgba(245, 158, 11, 0.32)',
                borderRadius: 6,
                fontSize: 11.5,
                display: 'flex',
                flexDirection: 'column',
                gap: 4,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 4 }}>
                <span className="mono" style={{ color: 'var(--cyan)', fontWeight: 700 }}>{sup.domain}</span>
                <span className="badge badge-amber">{sup.kyc_status}</span>
              </div>
              <div style={{ fontWeight: 600 }}>{sup.title}</div>
              <div style={{ color: 'var(--text-secondary)', fontSize: 11 }}>{sup.snippet}</div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 2 }}>
                <span className="mono" style={{ fontSize: 10, color: 'var(--text-muted)' }}>{sup.incoterm_status}</span>
                <a
                  href={sup.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  style={{ color: 'var(--cyan)', fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 3 }}
                >
                  Fuente URL <ExternalLink size={11} />
                </a>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Traceable Tavily Public Web Evidences Table */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
          <strong style={{ fontSize: 12 }}>
            Evidencias Web Verificables · URLs Reales ({evidences.length})
          </strong>
          <span className="badge badge-slate">Sanitizado Anti-Prompt-Injection · Max 650 chars/snippet</span>
        </div>
        <div style={{ maxHeight: 280, overflowY: 'auto', border: '1px solid var(--border-hairline)', borderRadius: 6 }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Fuente / Dominio</th>
                <th>Título &amp; Hallazgo Observado (Sanitizado)</th>
                <th>Epistémico</th>
                <th>Estado</th>
                <th>Enlace</th>
              </tr>
            </thead>
            <tbody>
              {evidences.map((ev) => (
                <tr key={ev.id} data-epistemic="HECHO OBSERVADO">
                  <td className="mono" style={{ fontSize: 11, whiteSpace: 'nowrap' }}>
                    <div style={{ color: 'var(--cyan)', fontWeight: 700 }}>{ev.domain ?? 'web'}</div>
                    <div style={{ color: 'var(--text-muted)', fontSize: 10 }}>{ev.agent_id} · {ev.published_date}</div>
                  </td>
                  <td style={{ fontSize: 11.5 }}>
                    <div style={{ fontWeight: 600 }}>{ev.title ?? ev.claim}</div>
                    <div style={{ color: 'var(--text-secondary)', marginTop: 2 }}>{ev.snippet ?? ev.claim}</div>
                  </td>
                  <td>
                    <span className="badge badge-emerald">{ev.epistemic_status}</span>
                  </td>
                  <td>
                    <span className={`badge ${ev.cache_hit ? 'badge-violet' : 'badge-cyan'}`}>
                      {ev.cache_hit ? 'CACHE HIT' : 'LIVE API'}
                    </span>
                  </td>
                  <td>
                    {ev.url ? (
                      <a
                        href={ev.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn btn-sm"
                        style={{ whiteSpace: 'nowrap' }}
                      >
                        Abrir <ExternalLink size={11} />
                      </a>
                    ) : (
                      <span className="mono" style={{ fontSize: 10 }}>N/A</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
