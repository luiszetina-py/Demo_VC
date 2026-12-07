import React, { useMemo, useState } from 'react';
import type { AgentNodeDef, EphemeralSubagentDef } from '../types/paymex';

interface AgentCatalogModalProps {
  isOpen: boolean;
  onClose: () => void;
  agents: AgentNodeDef[];
  ephemeralSubagents: EphemeralSubagentDef[];
  selectedAgentId: string | null;
  onSelectAgent: (id: string) => void;
}

export const AgentCatalogModal: React.FC<AgentCatalogModalProps> = ({
  isOpen,
  onClose,
  agents,
  ephemeralSubagents,
  selectedAgentId,
  onSelectAgent,
}) => {
  const [search, setSearch] = useState<string>('');
  const [layerFilter, setLayerFilter] = useState<string>('ALL');

  const layers = useMemo(() => Array.from(new Set(agents.map((a) => a.layer))), [agents]);

  const filtered = useMemo(() => {
    const q = search.toLowerCase();
    return agents.filter((a) => {
      const okLayer = layerFilter === 'ALL' || a.layer === layerFilter;
      const okSearch =
        !q ||
        a.id.toLowerCase().includes(q) ||
        a.name.toLowerCase().includes(q) ||
        a.purpose.toLowerCase().includes(q);
      return okLayer && okSearch;
    });
  }, [agents, search, layerFilter]);

  if (!isOpen) return null;

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Catálogo completo de los 33 Agentes Base">
      <div className="modal-card">
        <div className="panel-header">
          <h3 className="panel-title">Catálogo Tabular Completo · {agents.length} Agentes Base (AG-00..AG-32) + {ephemeralSubagents.length} Subagentes Deep Agents</h3>
          <button type="button" className="btn btn-sm" onClick={onClose}>
            Cerrar
          </button>
        </div>
        <div className="modal-scroll" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <input
              className="input"
              style={{ flex: 1, minWidth: 220 }}
              placeholder="Buscar por ID (AG-25), nombre o propósito..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select
              className="select"
              style={{ width: 260 }}
              value={layerFilter}
              onChange={(e) => setLayerFilter(e.target.value)}
            >
              <option value="ALL">Todas las capas (33 agentes)</option>
              {layers.map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Nombre</th>
                  <th>Capa / Rol</th>
                  <th>Propósito & Política</th>
                  <th>Permisos</th>
                  <th>Acción</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((a) => (
                  <tr
                    key={a.id}
                    style={selectedAgentId === a.id ? { background: 'rgba(0,212,255,0.08)' } : undefined}
                  >
                    <td className="mono" style={{ fontWeight: 700, color: 'var(--cyan)' }}>{a.id}</td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{a.name}</div>
                      <div className="mono" style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
                        {a.model_binding}
                      </div>
                    </td>
                    <td>
                      <div>{a.layer}</div>
                      <span className="badge badge-slate">{a.role_type}</span>
                    </td>
                    <td style={{ maxWidth: 340 }}>
                      <div style={{ fontSize: 11.5 }}>{a.purpose}</div>
                      <div style={{ fontSize: 10.5, color: '#FBBF24', marginTop: 2 }}>Política: {a.policy}</div>
                    </td>
                    <td className="mono" style={{ fontSize: 10.5 }}>
                      {a.permissions.join(', ')}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-sm btn-primary"
                        onClick={() => {
                          onSelectAgent(a.id);
                          onClose();
                        }}
                      >
                        Enfocar en 3D
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div>
            <div style={{ fontSize: 11.5, fontWeight: 600, marginBottom: 6 }}>
              {ephemeralSubagents.length} Subagentes Efímeros LangChain Deep Agents (desplegados bajo demanda con tope de tokens)
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {ephemeralSubagents.map((s) => (
                <span key={s.id} className="badge badge-violet">
                  {s.id} · {s.name} (padre {s.parent} · max {s.budget_tokens} tok)
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
