import React from 'react';
import {
  Activity,
  Box,
  Cpu,
  Eye,
  FileText,
  Layers,
  MapPin,
  ShoppingBag,
  Smartphone,
  Sliders,
  Users,
} from 'lucide-react';
import type { LLMHealth, TavilyHealth } from '../types/paymex';

export type ScreenTab =
  | 'orchestrator'
  | 'fde_studio'
  | 'radar'
  | 'influencers'
  | 'product'
  | 'control_room'
  | 'consumer_mobile'
  | 'merchant';

interface TopNavBarProps {
  activeTab: ScreenTab;
  onSelectTab: (tab: ScreenTab) => void;
  llmHealth: LLMHealth | null;
  tavilyHealth: TavilyHealth | null;
  intelligenceMode: 'demo' | 'live';
  lensActive: boolean;
  onToggleLens: () => void;
  onOpenCatalog: () => void;
  onOpenDossier: () => void;
  pendingApprovalsCount: number;
}

const TABS: Array<{ id: ScreenTab; label: string; icon: React.ReactNode }> = [
  { id: 'orchestrator', label: 'Orquestador 3D', icon: <Cpu size={14} /> },
  { id: 'fde_studio', label: 'FDE Studio (SDD-L4)', icon: <Sliders size={14} /> },
  { id: 'radar', label: 'Radar México (32)', icon: <MapPin size={14} /> },
  { id: 'influencers', label: 'Top Influencers', icon: <Users size={14} /> },
  { id: 'product', label: 'Producto & What-If', icon: <Box size={14} /> },
  { id: 'control_room', label: 'Control Room & ML', icon: <Activity size={14} /> },
  { id: 'consumer_mobile', label: 'Ver como usuario Pay Mex', icon: <Smartphone size={14} /> },
  { id: 'merchant', label: 'Para Comerciantes', icon: <ShoppingBag size={14} /> },
];

export const TopNavBar: React.FC<TopNavBarProps> = ({
  activeTab,
  onSelectTab,
  llmHealth,
  tavilyHealth,
  intelligenceMode,
  lensActive,
  onToggleLens,
  onOpenCatalog,
  onOpenDossier,
  pendingApprovalsCount,
}) => {
  const healthBadge =
    llmHealth?.status === 'CONECTADA'
      ? 'badge-emerald'
      : llmHealth?.status === 'DEGRADADO / RATE LIMITED'
        ? 'badge-amber'
        : 'badge-crimson';

  const tavilyBadge =
    tavilyHealth?.status === 'CONECTADA'
      ? 'badge-emerald'
      : tavilyHealth?.status === 'RATE LIMITED'
        ? 'badge-amber'
        : 'badge-slate';

  return (
    <>
      <div
        className="paymex-demo-ribbon"
        style={
          intelligenceMode === 'live'
            ? {
                background: 'rgba(16, 185, 129, 0.12)',
                borderBottomColor: 'rgba(16, 185, 129, 0.40)',
                color: '#A7F3D0',
              }
            : undefined
        }
      >
        <span>
          {intelligenceMode === 'live'
            ? 'LIVE WEB INTELLIGENCE (TAVILY + GROQ 120B) · Fuentes web públicas = HECHO OBSERVADO · Cálculos preliminares = ESTIMACIÓN DEL MODELO · Base Chaqueta Geo = DEMO - DATOS SIMULADOS'
            : 'DEMO - DATOS SIMULADOS · Slogan: "From social signals to products at your door." · Cero promesas de venta garantizada · Cero criptoactivos obligatorios'}
        </span>
        <span className="mono">
          HITL Pendientes: {pendingApprovalsCount} · Audit Ledger SHA-256 Activo
        </span>
      </div>

      <header className="paymex-topbar">
        <div className="paymex-brand">
          <div className="paymex-brand-mark">PM</div>
          <div>
            <div style={{ fontWeight: 700, fontSize: 13.5, letterSpacing: '0.02em' }}>
              PAY MEX <span style={{ color: 'var(--cyan)', fontWeight: 500 }}>· Living Neural Brain</span>
            </div>
            <div style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
              LangGraph + Deep Agents · Groq <span className="mono">openai/gpt-oss-120b</span> · Tavily Web · SDD Nivel 4
            </div>
          </div>
        </div>

        <nav className="paymex-nav" aria-label="Navegación principal Pay Mex">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              id={`nav-tab-${t.id}`}
              className={`paymex-nav-btn ${activeTab === t.id ? 'active' : ''}`}
              onClick={() => onSelectTab(t.id)}
            >
              {t.icon}
              <span>{t.label}</span>
            </button>
          ))}
        </nav>

        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <span
            className={`badge ${healthBadge}`}
            title={llmHealth?.detail ?? 'Verificando Groq'}
          >
            Groq {llmHealth?.model ?? 'openai/gpt-oss-120b'}: {llmHealth?.status ?? '...'}
          </span>
          <span
            id="badge-tavily-health"
            className={`badge ${tavilyBadge}`}
            title={tavilyHealth?.detail ?? 'Verificando Tavily Search API'}
          >
            Tavily: {tavilyHealth?.status ?? 'VERIFICANDO'}
          </span>

          <button
            type="button"
            id="btn-epistemic-lens"
            className={`btn btn-sm ${lensActive ? 'btn-primary' : ''}`}
            onClick={onToggleLens}
            title="Ilumina la procedencia epistémica de cada dato en pantalla"
          >
            <Eye size={13} />
            <span>Lente Epistémica: {lensActive ? 'ON' : 'OFF'}</span>
          </button>

          <button type="button" id="btn-agent-catalog" className="btn btn-sm" onClick={onOpenCatalog}>
            <Layers size={13} />
            <span>33 Agentes</span>
          </button>

          <button type="button" id="btn-executive-dossier" className="btn btn-sm" onClick={onOpenDossier}>
            <FileText size={13} />
            <span>Dossier / RFQ</span>
          </button>
        </div>
      </header>
    </>
  );
};
