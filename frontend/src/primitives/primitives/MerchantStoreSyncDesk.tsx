import React, { useState } from 'react';
import { paymexApi } from '../../api/client';
import type { StoreConnection, StoreProduct } from '../../types/paymex';

interface MerchantStoreSyncDeskProps {
  stores: StoreConnection[];
  storeProducts: StoreProduct[];
  onUpdated?: () => void;
}

const ELEVEN_STEPS = [
  '1. Conectar tienda (OAuth / API oficial o DEMO)',
  '2. Leer catálogo base y categorías activas',
  '3. Detectar brechas frente a señales México',
  '4. Recomendar productos con Opportunity Score',
  '5. Proponer margen neto post Landed Cost',
  '6. Elegir proveedor asiático verificado KYC',
  '7. Calcular Costo Puesto en México + <30d Gate',
  '8. Generar borrador importable sanitizado',
  '9. Solicitar Aprobación Humana (HITL obligatorio)',
  '10. Publicar en tienda tras aprobación explícita',
  '11. Monitorear ventas reales y retroalimentar AG-32',
];

export const MerchantStoreSyncDesk: React.FC<MerchantStoreSyncDeskProps> = ({
  stores,
  storeProducts,
  onUpdated,
}) => {
  const [platform, setPlatform] = useState<'shopify' | 'magento_adobe_commerce' | 'woocommerce'>('shopify');
  const [storeName, setStoreName] = useState<string>('Mi Tienda Moda MX [DEMO]');
  const [storeDomain, setStoreDomain] = useState<string>('modamx-demo.myshopify.com');
  const [busy, setBusy] = useState<boolean>(false);
  const [msg, setMsg] = useState<string | null>(null);

  const handleConnect = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const res = await paymexApi.connectStore(platform, storeName, storeDomain);
      setMsg(`Tienda '${res.store.store_name}' conectada en modo ${res.store.connector_status}.`);
      onUpdated?.();
    } finally {
      setBusy(false);
    }
  };

  const handlePushDraft = async (storeId: string) => {
    setBusy(true);
    setMsg(null);
    try {
      const res = await paymexApi.pushStoreRecommendation(storeId, 'prod_chaqueta_geo_2026', 1190.0);
      setMsg(
        `Borrador '${res.store_product.draft_title}' enviado a cola HITL (${res.approval.id}). No se publicará sin autorización humana.`,
      );
      onUpdated?.();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {/* 11-Step Merchant Workflow Strip */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
        {ELEVEN_STEPS.map((st, idx) => (
          <span
            key={st}
            className={`badge ${idx < 9 ? 'badge-cyan' : 'badge-amber'}`}
            style={{ fontSize: 10 }}
          >
            {st}
          </span>
        ))}
      </div>

      {/* Connect Store Form */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', padding: 10, background: 'var(--bg-inset)', border: '1px solid var(--border-hairline)', borderRadius: 6 }}>
        <select
          className="select"
          style={{ width: 210 }}
          aria-label="Plataforma de tienda"
          value={platform}
          onChange={(e) => setPlatform(e.target.value as 'shopify' | 'magento_adobe_commerce' | 'woocommerce')}
        >
          <option value="shopify">Shopify Admin API (DEMO)</option>
          <option value="woocommerce">WordPress / WooCommerce REST (DEMO)</option>
          <option value="magento_adobe_commerce">Magento / Adobe Commerce (DEMO)</option>
        </select>
        <input
          className="input"
          style={{ width: 210 }}
          aria-label="Nombre tienda"
          value={storeName}
          onChange={(e) => setStoreName(e.target.value)}
        />
        <input
          className="input"
          style={{ flex: 1, minWidth: 190 }}
          aria-label="Dominio tienda"
          value={storeDomain}
          onChange={(e) => setStoreDomain(e.target.value)}
        />
        <button type="button" className="btn btn-primary btn-sm" disabled={busy} onClick={handleConnect}>
          Conectar Tienda (Modo DEMO)
        </button>
      </div>

      {msg && (
        <div style={{ padding: '7px 10px', background: 'rgba(0,212,255,0.10)', border: '1px solid rgba(0,212,255,0.35)', borderRadius: 4, fontSize: 11.5 }}>
          {msg}
        </div>
      )}

      {/* Connected Stores Table */}
      <div style={{ overflowX: 'auto' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Tienda</th>
              <th>Plataforma</th>
              <th>Estado Conector</th>
              <th>Scopes OAuth</th>
              <th>Acción AG-29</th>
            </tr>
          </thead>
          <tbody>
            {stores.map((s) => (
              <tr key={s.id}>
                <td>
                  <div style={{ fontWeight: 600 }}>{s.store_name}</div>
                  <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>{s.store_domain}</div>
                </td>
                <td className="mono">{s.platform}</td>
                <td>
                  <span className={`badge ${s.connector_status === 'DEMO' ? 'badge-amber' : 'badge-slate'}`}>
                    {s.connector_status}
                  </span>
                </td>
                <td className="mono" style={{ fontSize: 10.5 }}>{s.oauth_scopes.join(', ') || 'Sin vincular'}</td>
                <td>
                  <button
                    type="button"
                    className="btn btn-sm btn-emerald"
                    disabled={busy}
                    onClick={() => handlePushDraft(s.id)}
                  >
                    Crear Borrador Chaqueta Geo (HITL)
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Draft Store Products */}
      <div>
        <div style={{ fontSize: 11.5, fontWeight: 600, marginBottom: 6 }}>
          Borradores Preparados (Publicación bloqueada sin aprobación HITL)
        </div>
        {storeProducts.map((sp) => (
          <div
            key={sp.id}
            style={{
              padding: 9,
              marginBottom: 6,
              background: 'var(--bg-inset)',
              border: '1px solid var(--border-hairline)',
              borderRadius: 4,
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: 8,
            }}
          >
            <div>
              <div style={{ fontWeight: 600 }}>{sp.draft_title}</div>
              <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{sp.draft_description_sanitized}</div>
            </div>
            <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
              <span className="mono">${sp.suggested_price_mxn.toFixed(0)} MXN</span>
              <span className={`badge ${sp.status === 'aprobado_demo' ? 'badge-emerald' : 'badge-amber'}`}>
                {sp.status}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
