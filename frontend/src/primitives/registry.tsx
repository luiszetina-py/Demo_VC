import React from 'react';
import type { OverviewPayload, PrimitiveId } from '../types/paymex';
import { AgentDAGTelemetryStream } from './primitives/AgentDAGTelemetryStream';
import { BuyWaitNegotiateDecisionCard } from './primitives/BuyWaitNegotiateDecisionCard';
import { CommentTaxonomyAnalyzer } from './primitives/CommentTaxonomyAnalyzer';
import { HITLApprovalQueue } from './primitives/HITLApprovalQueue';
import { HypothesisThesisBrief } from './primitives/HypothesisThesisBrief';
import { InfluencerCommerceGraphPanel } from './primitives/InfluencerCommerceGraphPanel';
import { LandedCostBreakdownMatrix } from './primitives/LandedCostBreakdownMatrix';
import { MerchantStoreSyncDesk } from './primitives/MerchantStoreSyncDesk';
import { MexicoGeoRadarMap } from './primitives/MexicoGeoRadarMap';
import { MobileConsumerTimeline } from './primitives/MobileConsumerTimeline';
import { NeuralBrain3DViewport } from './primitives/NeuralBrain3DViewport';
import { ParetoFrontierChart } from './primitives/ParetoFrontierChart';
import { SupplierComparisonGrid } from './primitives/SupplierComparisonGrid';
import { TavilyLiveEvidenceFeed } from './primitives/TavilyLiveEvidenceFeed';
import { WhatIfStressSimulator } from './primitives/WhatIfStressSimulator';

class PrimitiveErrorBoundary extends React.Component<
  { primitiveId: string; children: React.ReactNode },
  { hasError: boolean; errorMsg: string }
> {
  constructor(props: { primitiveId: string; children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, errorMsg: '' };
  }

  static getDerivedStateFromError(err: Error) {
    return { hasError: true, errorMsg: err.message };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: 12, border: '1px solid var(--crimson)', borderRadius: 4, color: '#FCA5A5', fontSize: 12 }}>
          <strong>Aislamiento ErrorBoundary ({this.props.primitiveId}):</strong> {this.state.errorMsg}
        </div>
      );
    }
    return this.props.children;
  }
}

export interface SharedRenderContext {
  overview: OverviewPayload;
  selectedAgentId: string | null;
  onSelectAgent: (id: string | null) => void;
  lensActive: boolean;
  reducedMotion: boolean;
  onToggleReducedMotion: () => void;
  onRefreshOverview: () => void;
}

export const SharedPrimitiveRenderer: React.FC<{
  primitiveId: PrimitiveId;
  title: string;
  ctx: SharedRenderContext;
}> = ({ primitiveId, title, ctx }) => {
  const { overview, selectedAgentId, onSelectAgent, lensActive, reducedMotion, onToggleReducedMotion, onRefreshOverview } = ctx;
  const demo = overview.demo_dataset;

  const renderInner = () => {
    switch (primitiveId) {
      case 'NeuralBrain3DViewport':
        return (
          <NeuralBrain3DViewport
            agents={overview.agents}
            edges={overview.edges}
            ephemeralSubagents={overview.ephemeral_subagent_templates}
            selectedAgentId={selectedAgentId}
            onSelectAgent={onSelectAgent}
            reducedMotion={reducedMotion}
            onToggleReducedMotion={onToggleReducedMotion}
            height={390}
          />
        );
      case 'MexicoGeoRadarMap':
        return <MexicoGeoRadarMap signals={demo.geo_signals} lensActive={lensActive} />;
      case 'ParetoFrontierChart':
        return <ParetoFrontierChart points={demo.pareto_points} monteCarlo={demo.monte_carlo_air} />;
      case 'LandedCostBreakdownMatrix':
        return <LandedCostBreakdownMatrix landedCost={demo.landed_cost_air} lensActive={lensActive} />;
      case 'WhatIfStressSimulator':
        return (
          <WhatIfStressSimulator
            productId={demo.product.id}
            initialLanded={demo.landed_cost_air}
            initialDelivery={demo.delivery_air}
            initialPolicy={demo.policy_air}
          />
        );
      case 'BuyWaitNegotiateDecisionCard':
        return <BuyWaitNegotiateDecisionCard policy={demo.policy_air} lensActive={lensActive} />;
      case 'InfluencerCommerceGraphPanel':
        return (
          <InfluencerCommerceGraphPanel
            creators={demo.creators}
            posts={demo.posts}
            productName={demo.product.name}
            lensActive={lensActive}
          />
        );
      case 'CommentTaxonomyAnalyzer':
        return (
          <CommentTaxonomyAnalyzer
            summary={demo.comment_summary}
            comments={demo.comments}
            intents={demo.comment_intents}
          />
        );
      case 'HypothesisThesisBrief':
        return (
          <HypothesisThesisBrief
            hypothesis={demo.hypothesis}
            trendScore={demo.trend_score}
            lensActive={lensActive}
          />
        );
      case 'SupplierComparisonGrid':
        return (
          <SupplierComparisonGrid
            suppliers={demo.suppliers}
            verifications={demo.verifications}
            quotes={demo.quotes}
            samples={demo.samples}
          />
        );
      case 'AgentDAGTelemetryStream':
        return (
          <AgentDAGTelemetryStream
            recentRuns={overview.recent_runs}
            onRunTriggered={() => onRefreshOverview()}
          />
        );
      case 'HITLApprovalQueue':
        return <HITLApprovalQueue approvals={overview.approvals} onUpdated={onRefreshOverview} />;
      case 'MerchantStoreSyncDesk':
        return (
          <MerchantStoreSyncDesk
            stores={overview.stores}
            storeProducts={overview.store_products}
            onUpdated={onRefreshOverview}
          />
        );
      case 'MobileConsumerTimeline':
        return (
          <MobileConsumerTimeline
            product={demo.product}
            hypothesis={demo.hypothesis}
            deliveryAir={demo.delivery_air}
            deliverySea={demo.delivery_sea}
            geoSignals={demo.geo_signals}
            milestones={demo.shipment.milestones}
            onQuoteRequested={onRefreshOverview}
          />
        );
      case 'TavilyLiveEvidenceFeed':
        return (
          <TavilyLiveEvidenceFeed
            recentRuns={overview.recent_runs}
            filters={overview.active_workspace.spec.middleware_pipeline.filters}
            lensActive={lensActive}
          />
        );
      default:
        return <div>Primitiva desconocida: {primitiveId}</div>;
    }
  };

  return (
    <section className="panel">
      <div className="panel-header">
        <h3 className="panel-title">{title}</h3>
        <span className="badge badge-slate">{primitiveId}</span>
      </div>
      <div className="panel-body">
        <PrimitiveErrorBoundary primitiveId={primitiveId}>{renderInner()}</PrimitiveErrorBoundary>
      </div>
    </section>
  );
};
