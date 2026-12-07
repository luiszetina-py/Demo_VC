import React, { useCallback, useEffect, useState } from 'react';
import { paymexApi } from './api/client';
import { AgentCatalogModal } from './components/AgentCatalogModal';
import { ExecutiveDossierModal } from './components/ExecutiveDossierModal';
import { FDEStudioWorkspace } from './components/FDEStudioWorkspace';
import { TopNavBar, type ScreenTab } from './components/TopNavBar';
import type { SharedRenderContext } from './primitives/registry';
import type { LLMHealth, OverviewPayload, SwarmRunRecord, TavilyHealth } from './types/paymex';
import { ConsumerMobileView } from './views/ConsumerMobileView';
import { ControlRoomView } from './views/ControlRoomView';
import { InfluencersView } from './views/InfluencersView';
import { MerchantView } from './views/MerchantView';
import { OrchestratorView } from './views/OrchestratorView';
import { ProductIntelView } from './views/ProductIntelView';
import { RadarView } from './views/RadarView';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ScreenTab>('orchestrator');
  const [overview, setOverview] = useState<OverviewPayload | null>(null);
  const [llmHealth, setLlmHealth] = useState<LLMHealth | null>(null);
  const [tavilyHealth, setTavilyHealth] = useState<TavilyHealth | null>(null);
  const [intelligenceMode, setIntelligenceMode] = useState<'demo' | 'live'>('demo');
  const [activeLiveRun, setActiveLiveRun] = useState<SwarmRunRecord | null>(null);
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>('AG-00');
  const [lensActive, setLensActive] = useState<boolean>(false);
  const [reducedMotion, setReducedMotion] = useState<boolean>(false);
  const [catalogOpen, setCatalogOpen] = useState<boolean>(false);
  const [dossierOpen, setDossierOpen] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchAll = useCallback(async () => {
    try {
      const [ov, connHealth] = await Promise.all([
        paymexApi.getOverview(),
        paymexApi.getConnectorsHealth().catch(() => null),
      ]);
      setOverview(ov);
      if (connHealth) {
        setLlmHealth(connHealth.groq);
        setTavilyHealth(connHealth.tavily);
      } else {
        const health = await paymexApi.getLLMHealth();
        setLlmHealth(health);
      }
      setError(null);
    } catch (err) {
      setError(`Error conectando con Pay Mex backend: ${String(err)}`);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      paymexApi.getOverview(),
      paymexApi.getConnectorsHealth().catch(() => null),
    ])
      .then(async ([ov, connHealth]) => {
        if (!active) return;
        setOverview(ov);
        if (connHealth) {
          setLlmHealth(connHealth.groq);
          setTavilyHealth(connHealth.tavily);
        } else {
          const health = await paymexApi.getLLMHealth();
          if (active) setLlmHealth(health);
        }
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(`Error conectando con Pay Mex backend: ${String(err)}`);
      });
    return () => {
      active = false;
    };
  }, []);

  const rootClasses = [
    'paymex-shell',
    lensActive ? 'epistemic-lens-active' : '',
    reducedMotion ? 'reduced-motion' : '',
  ]
    .filter(Boolean)
    .join(' ');

  if (error && !overview) {
    return (
      <div className={rootClasses} style={{ padding: 32 }}>
        <div className="panel" style={{ maxWidth: 680, margin: '40px auto' }}>
          <div className="panel-header">
            <h2 className="panel-title">PAY MEX · Diagnóstico de Arranque</h2>
          </div>
          <div className="panel-body">
            <p style={{ color: '#FCA5A5' }}>{error}</p>
            <button type="button" className="btn btn-primary" onClick={() => void fetchAll()}>
              Reintentar conexión
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!overview) {
    return (
      <div className={rootClasses} style={{ display: 'grid', placeItems: 'center', minHeight: '100vh' }}>
        <div className="mono" style={{ color: 'var(--cyan)' }}>
          Inicializando PAY MEX Living Neural Brain &amp; SDD Nivel 4...
        </div>
      </div>
    );
  }

  const pendingApprovalsCount = overview.approvals.filter((a) => a.status === 'pending').length;

  const renderCtx: SharedRenderContext = {
    overview,
    selectedAgentId,
    onSelectAgent: setSelectedAgentId,
    lensActive,
    reducedMotion,
    onToggleReducedMotion: () => setReducedMotion((v) => !v),
    onRefreshOverview: () => void fetchAll(),
  };

  return (
    <div className={rootClasses}>
      <TopNavBar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        llmHealth={llmHealth}
        tavilyHealth={tavilyHealth}
        intelligenceMode={intelligenceMode}
        lensActive={lensActive}
        onToggleLens={() => setLensActive((v) => !v)}
        onOpenCatalog={() => setCatalogOpen(true)}
        onOpenDossier={() => setDossierOpen(true)}
        pendingApprovalsCount={pendingApprovalsCount}
      />

      <main className="paymex-main">
        {activeTab === 'orchestrator' && (
          <OrchestratorView
            overview={overview}
            selectedAgentId={selectedAgentId}
            onSelectAgent={setSelectedAgentId}
            intelligenceMode={intelligenceMode}
            onChangeMode={setIntelligenceMode}
            activeLiveRun={activeLiveRun}
            onLiveRunCompleted={(run) => {
              setActiveLiveRun(run);
              setIntelligenceMode('live');
              void fetchAll();
            }}
            lensActive={lensActive}
            reducedMotion={reducedMotion}
            onToggleReducedMotion={() => setReducedMotion((v) => !v)}
            onNavigateTab={setActiveTab}
            onOpenCatalog={() => setCatalogOpen(true)}
            onRefresh={() => void fetchAll()}
          />
        )}

        {activeTab === 'fde_studio' && (
          <FDEStudioWorkspace
            overview={overview}
            renderCtx={renderCtx}
            onWorkspaceChanged={() => void fetchAll()}
          />
        )}

        {activeTab === 'radar' && (
          <RadarView
            overview={overview}
            intelligenceMode={intelligenceMode}
            activeLiveRun={activeLiveRun}
            lensActive={lensActive}
            onNavigateTab={setActiveTab}
            onOpenDossier={() => setDossierOpen(true)}
          />
        )}

        {activeTab === 'influencers' && (
          <InfluencersView overview={overview} lensActive={lensActive} />
        )}

        {activeTab === 'product' && (
          <ProductIntelView
            overview={overview}
            lensActive={lensActive}
            onOpenDossier={() => setDossierOpen(true)}
            onNavigateTab={setActiveTab}
            onRefresh={() => void fetchAll()}
          />
        )}

        {activeTab === 'control_room' && (
          <ControlRoomView
            overview={overview}
            lensActive={lensActive}
            onRefresh={() => void fetchAll()}
          />
        )}

        {activeTab === 'consumer_mobile' && (
          <ConsumerMobileView overview={overview} onRefresh={() => void fetchAll()} />
        )}

        {activeTab === 'merchant' && (
          <MerchantView overview={overview} onRefresh={() => void fetchAll()} />
        )}
      </main>

      <AgentCatalogModal
        isOpen={catalogOpen}
        onClose={() => setCatalogOpen(false)}
        agents={overview.agents}
        ephemeralSubagents={overview.ephemeral_subagent_templates}
        selectedAgentId={selectedAgentId}
        onSelectAgent={(id) => {
          setSelectedAgentId(id);
          setActiveTab('orchestrator');
        }}
      />

      <ExecutiveDossierModal
        isOpen={dossierOpen}
        onClose={() => setDossierOpen(false)}
        productId={overview.demo_dataset.product.id}
      />
    </div>
  );
};

export default App;
