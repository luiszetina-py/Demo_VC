import React, { useEffect, useState } from 'react';
import { paymexApi } from '../api/client';

interface ExecutiveDossierModalProps {
  isOpen: boolean;
  onClose: () => void;
  productId: string;
}

export const ExecutiveDossierModal: React.FC<ExecutiveDossierModalProps> = ({
  isOpen,
  onClose,
  productId,
}) => {
  const [dossier, setDossier] = useState<{
    ten_point_validation: Record<string, { status: string; detail: string }>;
    rfq_es: string;
    rfq_en: string;
    generated_at: string;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    paymexApi
      .getDossier(productId)
      .then((d) => {
        setDossier(d);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [isOpen, productId]);

  if (!isOpen) return null;

  const downloadFile = (filename: string, content: string, mime: string) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Executive Dossier y RFQ Bilingüe">
      <div className="modal-card">
        <div className="panel-header">
          <h3 className="panel-title">Executive Dossier &amp; Bilingual RFQ Export (HITL Draft)</h3>
          <div style={{ display: 'flex', gap: 6 }}>
            {dossier && (
              <>
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  onClick={() =>
                    downloadFile(
                      'paymex-dossier-rfq.md',
                      `# PAY MEX EXECUTIVE DOSSIER\n\n## RFQ (ES)\n${dossier.rfq_es}\n\n## RFQ (EN)\n${dossier.rfq_en}\n`,
                      'text/markdown',
                    )
                  }
                >
                  Exportar Markdown
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => downloadFile('paymex-dossier.json', JSON.stringify(dossier, null, 2), 'application/json')}
                >
                  Exportar JSON
                </button>
                <button type="button" className="btn btn-sm" onClick={() => window.print()}>
                  Imprimir / PDF
                </button>
              </>
            )}
            <button type="button" className="btn btn-sm" onClick={onClose}>
              Cerrar
            </button>
          </div>
        </div>
        <div className="modal-scroll" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {error && <div style={{ color: '#FCA5A5' }}>{error}</div>}
          {!dossier && !error && <div>Cargando Dossier &amp; RFQ...</div>}
          {dossier && (
            <>
              <div>
                <div style={{ fontWeight: 600, marginBottom: 6 }}>Validación de 10 Puntos por Producto (Chaqueta Geo 2026 · DEMO)</div>
                <div className="grid-12" style={{ gap: 8 }}>
                  {Object.entries(dossier.ten_point_validation).map(([k, v]) => (
                    <div key={k} className="col-span-6 kpi-box">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span className="mono" style={{ fontSize: 11, fontWeight: 700 }}>{k}</span>
                        <span className={`badge ${v.status === 'pass' ? 'badge-emerald' : 'badge-amber'}`}>{v.status}</span>
                      </div>
                      <div style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginTop: 4 }}>{v.detail}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="grid-12" style={{ gap: 10 }}>
                <div className="col-span-6 kpi-box">
                  <div className="kpi-label">Borrador RFQ (Español · Sujeto a HITL)</div>
                  <pre className="mono" style={{ whiteSpace: 'pre-wrap', fontSize: 11, margin: '6px 0 0' }}>{dossier.rfq_es}</pre>
                </div>
                <div className="col-span-6 kpi-box">
                  <div className="kpi-label">Draft RFQ (English · HITL Required)</div>
                  <pre className="mono" style={{ whiteSpace: 'pre-wrap', fontSize: 11, margin: '6px 0 0' }}>{dossier.rfq_en}</pre>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
