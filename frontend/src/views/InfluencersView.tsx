import React from 'react';
import { CommentTaxonomyAnalyzer } from '../primitives/primitives/CommentTaxonomyAnalyzer';
import { InfluencerCommerceGraphPanel } from '../primitives/primitives/InfluencerCommerceGraphPanel';
import type { OverviewPayload } from '../types/paymex';

interface InfluencersViewProps {
  overview: OverviewPayload;
  lensActive: boolean;
}

export const InfluencersView: React.FC<InfluencersViewProps> = ({ overview, lensActive }) => {
  const demo = overview.demo_dataset;
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">Panel Top Influencers &amp; Grafo Influencer-to-Commerce</h2>
          <span className="badge badge-amber">DEMO - DATOS SIMULADOS · Ranking multicriterio sin sesgo de seguidores</span>
        </div>
        <div className="panel-body">
          <InfluencerCommerceGraphPanel
            creators={demo.creators}
            posts={demo.posts}
            productName={demo.product.name}
            lensActive={lensActive}
          />
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Motor de Minería de Comentarios (8 Categorías + Deduplicación)</h3>
          <span className="badge badge-cyan">AG-11 / AG-12 / AG-13</span>
        </div>
        <div className="panel-body">
          <CommentTaxonomyAnalyzer
            summary={demo.comment_summary}
            comments={demo.comments}
            intents={demo.comment_intents}
          />
        </div>
      </section>
    </div>
  );
};
