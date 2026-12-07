import React from 'react';
import type { MonteCarloSummary, ParetoPoint } from '../../types/paymex';

interface ParetoFrontierChartProps {
  points: ParetoPoint[];
  monteCarlo: MonteCarloSummary;
}

export const ParetoFrontierChart: React.FC<ParetoFrontierChartProps> = ({
  points,
  monteCarlo,
}) => {
  const maxCost = Math.max(800, ...points.map((p) => p.unit_landed_cost_mxn)) * 1.06;
  const minCost = Math.min(350, ...points.map((p) => p.unit_landed_cost_mxn)) * 0.9;
  const maxDays = Math.max(52, ...points.map((p) => p.total_days_max)) + 4;
  const maxBin = Math.max(1, ...monteCarlo.histogram_bins.map((b) => b.count));

  const w = 440;
  const h = 200;
  const pad = 32;

  const scaleX = (days: number) => pad + (days / maxDays) * (w - pad * 2);
  const scaleY = (cost: number) =>
    h - pad - ((cost - minCost) / Math.max(1, maxCost - minCost)) * (h - pad * 2);

  const optimal = points
    .filter((p) => p.is_pareto_optimal)
    .sort((a, b) => a.total_days_max - b.total_days_max);

  const polylinePts = optimal
    .map((p) => `${scaleX(p.total_days_max).toFixed(1)},${scaleY(p.unit_landed_cost_mxn).toFixed(1)}`)
    .join(' ');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 12 }}>
        {/* Pareto Frontier SVG */}
        <div style={{ background: 'var(--bg-inset)', border: '1px solid var(--border-hairline)', borderRadius: 6, padding: 10 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span style={{ fontSize: 11.5, fontWeight: 600 }}>Frontera de Pareto (Costo MXN/u vs Días Totales)</span>
            <span className="badge badge-cyan">Multiobjetivo JIT</span>
          </div>
          <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 190 }}>
            <line x1={pad} y1={h - pad} x2={w - pad} y2={h - pad} stroke="#334155" strokeWidth={1} />
            <line x1={pad} y1={pad} x2={pad} y2={h - pad} stroke="#334155" strokeWidth={1} />
            {/* 30-day gate threshold line */}
            <line
              x1={scaleX(30)}
              y1={pad}
              x2={scaleX(30)}
              y2={h - pad}
              stroke="#F59E0B"
              strokeDasharray="4 3"
              strokeWidth={1.2}
            />
            <text x={scaleX(30) + 4} y={pad + 10} fill="#FBBF24" fontSize="9">
              Umbral 30d
            </text>

            {optimal.length > 1 && (
              <polyline fill="none" stroke="#00D4FF" strokeWidth={1.6} points={polylinePts} />
            )}

            {points.map((pt) => {
              const cx = scaleX(pt.total_days_max);
              const cy = scaleY(pt.unit_landed_cost_mxn);
              return (
                <g key={pt.id}>
                  <circle
                    cx={cx}
                    cy={cy}
                    r={pt.is_pareto_optimal ? 5.5 : 4}
                    fill={pt.is_pareto_optimal ? '#00D4FF' : '#64748B'}
                    stroke="#04070F"
                    strokeWidth={1.2}
                  />
                  <title>
                    {`${pt.label}: $${pt.unit_landed_cost_mxn} MXN/u · ${pt.total_days_max}d · Margen ${pt.net_margin_pct}%`}
                  </title>
                </g>
              );
            })}
            <text x={w / 2 - 40} y={h - 6} fill="#94A3B8" fontSize="10">
              Plazo máximo (días)
            </text>
          </svg>
        </div>

        {/* Monte Carlo Distribution */}
        <div style={{ background: 'var(--bg-inset)', border: '1px solid var(--border-hairline)', borderRadius: 6, padding: 10 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span style={{ fontSize: 11.5, fontWeight: 600 }}>
              Monte Carlo ({monteCarlo.trials} escenarios FX/Flete/Aduana)
            </span>
            <span className="badge badge-emerald">
              P(&gt;0% margen): {(monteCarlo.prob_positive_margin * 100).toFixed(0)}%
            </span>
          </div>

          <div className="kpi-strip" style={{ marginBottom: 8 }}>
            <div className="kpi-box">
              <div className="kpi-label">P10 Margen</div>
              <div className="kpi-value">{monteCarlo.p10_net_margin_pct.toFixed(1)}%</div>
            </div>
            <div className="kpi-box">
              <div className="kpi-label">P50 Mediana</div>
              <div className="kpi-value" style={{ color: 'var(--cyan)' }}>{monteCarlo.p50_net_margin_pct.toFixed(1)}%</div>
            </div>
            <div className="kpi-box">
              <div className="kpi-label">P90 Optimista</div>
              <div className="kpi-value" style={{ color: 'var(--emerald)' }}>{monteCarlo.p90_net_margin_pct.toFixed(1)}%</div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'flex-end', gap: 4, height: 84, paddingTop: 8 }}>
            {monteCarlo.histogram_bins.map((b) => (
              <div
                key={b.range_label}
                title={`${b.range_label}: ${b.count} corridas`}
                style={{
                  flex: 1,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  height: '100%',
                  justifyContent: 'flex-end',
                }}
              >
                <div
                  style={{
                    width: '100%',
                    height: `${Math.max(8, (b.count / maxBin) * 68)}px`,
                    background: b.midpoint >= 18 ? 'var(--cyan)' : 'var(--amber)',
                    borderRadius: '2px 2px 0 0',
                  }}
                />
                <span className="mono" style={{ fontSize: 8.5, color: 'var(--text-muted)', marginTop: 2 }}>
                  {b.midpoint.toFixed(0)}%
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
