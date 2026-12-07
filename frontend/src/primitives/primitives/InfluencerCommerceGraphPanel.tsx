import React, { useMemo, useState } from 'react';
import { EpistemicBadge } from '../../components/EpistemicBadge';
import type { Creator } from '../../types/paymex';

interface InfluencerCommerceGraphPanelProps {
  creators: Creator[];
  posts: Array<Record<string, unknown>>;
  productName: string;
  lensActive?: boolean;
}

export const InfluencerCommerceGraphPanel: React.FC<InfluencerCommerceGraphPanelProps> = ({
  creators,
  posts,
  productName,
  lensActive,
}) => {
  const [platformFilter, setPlatformFilter] = useState<string>('ALL');
  const [stateFilter, setStateFilter] = useState<string>('ALL');
  const [organicOnly, setOrganicOnly] = useState<boolean>(false);

  const filteredCreators = useMemo(() => {
    return creators
      .filter((c) => (platformFilter === 'ALL' ? true : c.platform === platformFilter))
      .filter((c) => (stateFilter === 'ALL' ? true : c.state_code === stateFilter))
      .filter((c) => (organicOnly ? c.organic_vs_sponsored_ratio >= 0.75 : true))
      .sort((a, b) => b.creator_quality_score - a.creator_quality_score);
  }, [creators, platformFilter, stateFilter, organicOnly]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {/* Graph Topology Ribbon */}
      <div
        style={{
          padding: 10,
          background: 'var(--bg-inset)',
          border: '1px solid var(--border-hairline)',
          borderRadius: 6,
          overflowX: 'auto',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
          <span style={{ fontSize: 11.5, fontWeight: 600 }}>
            Influencer-to-Commerce Graph (Separación Orgánico vs Patrocinado · Cero ventas inventadas)
          </span>
          <EpistemicBadge label="SIMULACIÓN / DEMO" source="AG-09/AG-14 Graph" lensActive={lensActive} />
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, minWidth: 620, fontSize: 11 }}>
          {[
            { label: 'CREADOR', sub: `${filteredCreators.length} perfiles` },
            { label: 'PUBLICACIÓN', sub: `${posts.length} clips` },
            { label: 'PRODUCTO', sub: productName },
            { label: 'ESTADO AGREGADO', sub: 'CDMX · NL · JAL' },
            { label: 'SEÑAL INTENCIÓN', sub: 'Comentarios compra' },
            { label: 'VENTAS VERIFICADAS', sub: 'Ventas no verificadas aún', warn: true },
          ].map((node, idx, arr) => (
            <React.Fragment key={node.label}>
              <div
                style={{
                  flex: 1,
                  padding: '6px 8px',
                  borderRadius: 4,
                  background: node.warn ? 'rgba(245, 158, 11, 0.12)' : 'var(--bg-elevated)',
                  border: node.warn ? '1px solid rgba(245, 158, 11, 0.40)' : '1px solid var(--border-strong)',
                }}
              >
                <div className="mono" style={{ fontSize: 10, color: node.warn ? '#FBBF24' : 'var(--cyan)', fontWeight: 700 }}>
                  {node.label}
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-primary)' }}>{node.sub}</div>
              </div>
              {idx < arr.length - 1 && (
                <span className="mono" style={{ color: 'var(--text-muted)' }}>→</span>
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
        <select
          className="select"
          style={{ width: 'auto' }}
          aria-label="Filtrar plataforma"
          value={platformFilter}
          onChange={(e) => setPlatformFilter(e.target.value)}
        >
          <option value="ALL">Todas las plataformas</option>
          <option value="TikTok">TikTok</option>
          <option value="Instagram Reels">Instagram Reels</option>
          <option value="YouTube Shorts">YouTube Shorts</option>
        </select>

        <select
          className="select"
          style={{ width: 'auto' }}
          aria-label="Filtrar estado creador"
          value={stateFilter}
          onChange={(e) => setStateFilter(e.target.value)}
        >
          <option value="ALL">Todos los estados</option>
          <option value="CDMX">CDMX</option>
          <option value="NL">Nuevo León</option>
          <option value="JAL">Jalisco</option>
        </select>

        <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11.5, cursor: 'pointer' }}>
          <input type="checkbox" checked={organicOnly} onChange={(e) => setOrganicOnly(e.target.checked)} />
          Solo creadores predominantemente orgánicos (≥75%)
        </label>

        <span style={{ fontSize: 11, color: 'var(--text-muted)', marginLeft: 'auto' }}>
          Ordenado por Quality Score multicriterio (jamás por seguidores brutos)
        </span>
      </div>

      {/* Transparent Creator Table */}
      <div style={{ overflowX: 'auto' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Creador (Demo)</th>
              <th>Plataforma / Estado</th>
              <th>Seguidores vs Engagement</th>
              <th>Intención en Comentarios</th>
              <th>Orgánico vs Pautado</th>
              <th>Quality Score</th>
              <th>Nota de Autenticidad</th>
            </tr>
          </thead>
          <tbody>
            {filteredCreators.map((c) => {
              const post = posts.find((p) => p.creator_id === c.id);
              return (
                <tr key={c.id}>
                  <td>
                    <div className="mono" style={{ fontWeight: 700, color: 'var(--cyan)' }}>{c.handle}</div>
                    <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{c.display_name}</div>
                  </td>
                  <td>
                    <div>{c.platform}</div>
                    <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>{c.state_name}</div>
                  </td>
                  <td className="mono">
                    <div>{(c.followers / 1000).toFixed(1)}k seg.</div>
                    <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>Eng: {c.engagement_rate.toFixed(1)}%</div>
                  </td>
                  <td className="mono" style={{ color: c.purchase_intent_comment_ratio >= 0.35 ? 'var(--emerald)' : 'var(--amber)' }}>
                    {(c.purchase_intent_comment_ratio * 100).toFixed(0)}% intención
                  </td>
                  <td className="mono">
                    {(c.organic_vs_sponsored_ratio * 100).toFixed(0)}% orgánico
                    <div style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
                      {post ? String(post.sponsored_disclosure ?? '') : ''}
                    </div>
                  </td>
                  <td>
                    <span className="badge badge-cyan">{c.creator_quality_score.toFixed(1)}/100</span>
                  </td>
                  <td style={{ fontSize: 11, maxWidth: 260, color: 'var(--text-secondary)' }}>
                    {c.authenticity_note}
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
