import React from 'react';
import type { CommentIntentRecord, CommentRecord } from '../../types/paymex';

interface CommentTaxonomyAnalyzerProps {
  summary: {
    total_raw_comments: number;
    unique_comments: number;
    duplicates_removed: number;
    category_counts: Record<string, number>;
    category_ratios_pct: Record<string, number>;
    weekly_ratios: Array<Record<string, unknown>>;
    avg_price_willingness_mxn: number | null;
  };
  comments: CommentRecord[];
  intents: CommentIntentRecord[];
}

const CAT_LABELS: Record<string, { label: string; color: string }> = {
  intencion: { label: '1. Intención de compra', color: '#10B981' },
  precio: { label: '2. Precio / Presupuesto', color: '#00D4FF' },
  disponibilidad: { label: '3. Disponibilidad / Tallas', color: '#38BDF8' },
  calidad: { label: '4. Calidad / Material', color: '#8B5CF6' },
  alternativas: { label: '5. Alternativas', color: '#94A3B8' },
  recomendacion: { label: '6. Recomendación', color: '#34D399' },
  insatisfaccion: { label: '7. Insatisfacción / Riesgo', color: '#EF4444' },
  spam: { label: '8. Spam / No relevante', color: '#475569' },
};

export const CommentTaxonomyAnalyzer: React.FC<CommentTaxonomyAnalyzerProps> = ({
  summary,
  comments,
  intents,
}) => {
  const intentMap = new Map(intents.map((i) => [i.comment_id, i]));
  const maxCount = Math.max(1, ...Object.values(summary.category_counts));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div className="kpi-strip">
        <div className="kpi-box">
          <div className="kpi-label">Comentarios Únicos</div>
          <div className="kpi-value">{summary.unique_comments} / {summary.total_raw_comments}</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Duplicados Eliminados</div>
          <div className="kpi-value" style={{ color: 'var(--amber)' }}>{summary.duplicates_removed}</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-label">Disposición de Precio</div>
          <div className="kpi-value" style={{ color: 'var(--cyan)' }}>
            {summary.avg_price_willingness_mxn ? `$${summary.avg_price_willingness_mxn.toFixed(0)} MXN` : 'N/A'}
          </div>
        </div>
      </div>

      {/* 8 Categories Bar Distribution */}
      <div style={{ background: 'var(--bg-inset)', border: '1px solid var(--border-hairline)', borderRadius: 6, padding: 10 }}>
        <div style={{ fontSize: 11.5, fontWeight: 600, marginBottom: 8 }}>
          Taxonomía Obligatoria (8 Categorías · Deduplicación SHA-256)
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          {Object.entries(CAT_LABELS).map(([key, meta]) => {
            const cnt = summary.category_counts[key] ?? 0;
            const pct = summary.category_ratios_pct[key] ?? 0;
            return (
              <div key={key} style={{ display: 'grid', gridTemplateColumns: '175px 1fr 78px', gap: 8, alignItems: 'center', fontSize: 11.5 }}>
                <span>{meta.label}</span>
                <div style={{ height: 8, background: '#0E1629', borderRadius: 3, overflow: 'hidden' }}>
                  <div style={{ width: `${(cnt / maxCount) * 100}%`, height: '100%', background: meta.color }} />
                </div>
                <span className="mono" style={{ textAlign: 'right', fontSize: 11 }}>
                  {cnt} ({pct.toFixed(1)}%)
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Sanitized Comments Sample */}
      <div style={{ maxHeight: 200, overflowY: 'auto', border: '1px solid var(--border-hairline)', borderRadius: 4 }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Estado</th>
              <th>Comentario (Sanitizado)</th>
              <th>Categoría AG-12</th>
            </tr>
          </thead>
          <tbody>
            {comments.slice(0, 9).map((c) => {
              const ci = intentMap.get(c.id);
              return (
                <tr key={c.id} style={c.is_duplicate ? { opacity: 0.45 } : undefined}>
                  <td className="mono">{c.state_code}</td>
                  <td>
                    {c.text_sanitized}{' '}
                    {c.is_duplicate && <span className="badge badge-amber">DUPLICADO</span>}
                  </td>
                  <td>
                    <span className="badge badge-slate">{ci?.category ?? 'n/a'}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
