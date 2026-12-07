import React from 'react';
import { MobileConsumerTimeline } from '../primitives/primitives/MobileConsumerTimeline';
import type { OverviewPayload } from '../types/paymex';

interface ConsumerMobileViewProps {
  overview: OverviewPayload;
  onRefresh: () => void;
}

export const ConsumerMobileView: React.FC<ConsumerMobileViewProps> = ({
  overview,
  onRefresh,
}) => {
  const demo = overview.demo_dataset;
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12, alignItems: 'center' }}>
      <div style={{ maxWidth: 680, textAlign: 'center', fontSize: 12, color: 'var(--text-secondary)' }}>
        <strong>Vista Experiencia Consumidor (&quot;Ver como usuario de Pay Mex&quot;)</strong> — Diseño móvil legible con
        consentimiento explícito de ubicación, comparación local vs importación, compuerta &lt;30 días transparente y
        línea de tiempo de 9 etapas sin cobros automáticos.
      </div>
      <MobileConsumerTimeline
        product={demo.product}
        hypothesis={demo.hypothesis}
        deliveryAir={demo.delivery_air}
        deliverySea={demo.delivery_sea}
        geoSignals={demo.geo_signals}
        milestones={demo.shipment.milestones}
        onQuoteRequested={onRefresh}
      />
    </div>
  );
};
