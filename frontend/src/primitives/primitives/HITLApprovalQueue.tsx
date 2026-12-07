import React, { useState } from 'react';
import { paymexApi } from '../../api/client';
import type { ApprovalRecord } from '../../types/paymex';

interface HITLApprovalQueueProps {
  approvals: ApprovalRecord[];
  onUpdated?: () => void;
}

export const HITLApprovalQueue: React.FC<HITLApprovalQueueProps> = ({
  approvals,
  onUpdated,
}) => {
  const [approverName, setApproverName] = useState<string>('Director Operaciones MX');
  const [note, setNote] = useState<string>('Verificado cumplimiento KYC, Landed Cost y etiqueta DEMO.');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleDecide = async (id: string, decision: 'approved' | 'rejected') => {
    setBusyId(id);
    setFeedback(null);
    try {
      const res = await paymexApi.decideApproval(id, decision, approverName, note);
      setFeedback(
        `Decisión '${res.approval.status.toUpperCase()}' registrada en Audit Ledger (hash ${res.audit_event.event_hash.slice(0, 12)}...).`,
      );
      onUpdated?.();
    } catch (err) {
      setFeedback(`Error HITL: ${String(err)}`);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
        <input
          className="input"
          style={{ width: 200 }}
          aria-label="Nombre del aprobador humano"
          value={approverName}
          onChange={(e) => setApproverName(e.target.value)}
          placeholder="Nombre aprobador HITL"
        />
        <input
          className="input"
          style={{ flex: 1, minWidth: 220 }}
          aria-label="Nota de auditoría HITL"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Nota de decisión auditable"
        />
      </div>

      {feedback && (
        <div
          style={{
            padding: '6px 10px',
            background: 'rgba(16, 185, 129, 0.12)',
            border: '1px solid rgba(16, 185, 129, 0.35)',
            borderRadius: 4,
            fontSize: 11.5,
            color: '#6EE7B7',
          }}
        >
          {feedback}
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {approvals.map((apr) => (
          <div
            key={apr.id}
            style={{
              padding: 10,
              background: 'var(--bg-inset)',
              border: '1px solid var(--border-hairline)',
              borderRadius: 6,
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: 10,
            }}
          >
            <div style={{ flex: 1, minWidth: 240 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                <span className="mono" style={{ fontSize: 10.5, color: 'var(--cyan)' }}>{apr.id}</span>
                <span className={`badge ${apr.status === 'approved' ? 'badge-emerald' : apr.status === 'rejected' ? 'badge-crimson' : 'badge-amber'}`}>
                  {apr.status.toUpperCase()}
                </span>
                <span className="badge badge-slate">Riesgo: {apr.risk_level}</span>
                {apr.langgraph_thread_id && <span className="badge badge-violet">LangGraph interrupt()</span>}
              </div>
              <div style={{ fontWeight: 600, marginTop: 4 }}>{apr.title}</div>
              <div style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginTop: 2 }}>{apr.summary}</div>
              {apr.decided_by_human && (
                <div className="mono" style={{ fontSize: 10.5, color: 'var(--emerald)', marginTop: 3 }}>
                  Decidido por {apr.decided_by_human} · {apr.decision_note}
                </div>
              )}
            </div>

            {apr.status === 'pending' && (
              <div style={{ display: 'flex', gap: 6 }}>
                <button
                  type="button"
                  className="btn btn-emerald btn-sm"
                  disabled={busyId === apr.id}
                  onClick={() => handleDecide(apr.id, 'approved')}
                >
                  Aprobar (HITL)
                </button>
                <button
                  type="button"
                  className="btn btn-crimson btn-sm"
                  disabled={busyId === apr.id}
                  onClick={() => handleDecide(apr.id, 'rejected')}
                >
                  Rechazar
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
