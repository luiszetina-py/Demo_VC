import React from 'react';
import { HITLApprovalQueue } from '../primitives/primitives/HITLApprovalQueue';
import { MerchantStoreSyncDesk } from '../primitives/primitives/MerchantStoreSyncDesk';
import type { OverviewPayload } from '../types/paymex';

interface MerchantViewProps {
  overview: OverviewPayload;
  onRefresh: () => void;
}

export const MerchantView: React.FC<MerchantViewProps> = ({ overview, onRefresh }) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">Pay Mex para Comerciantes · Shopify, Magento / Adobe Commerce &amp; WooCommerce</h2>
          <span className="badge badge-amber">DEMO · Publicación exclusiva con aprobación humana (HITL)</span>
        </div>
        <div className="panel-body">
          <MerchantStoreSyncDesk
            stores={overview.stores}
            storeProducts={overview.store_products}
            onUpdated={onRefresh}
          />
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Aprobaciones HITL de Tienda &amp; Catálogo</h3>
        </div>
        <div className="panel-body">
          <HITLApprovalQueue
            approvals={overview.approvals.filter((a) => a.action_type === 'publish_store_product' || a.status === 'pending')}
            onUpdated={onRefresh}
          />
        </div>
      </section>
    </div>
  );
};
