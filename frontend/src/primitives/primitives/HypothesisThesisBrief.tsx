import React from 'react';
import { EpistemicBadge } from '../../components/EpistemicBadge';
import type { HypothesisRecord, TrendScore } from '../../types/paymex';

interface HypothesisThesisBriefProps {
  hypothesis: HypothesisRecord;
  trendScore: TrendScore;
  lensActive?: boolean;
}

export const HypothesisThesisBrief: React.FC<HypothesisThesisBriefProps> = ({
  hypothesis,
  trendScore,
  lensActive,
}) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <EpistemicBadge label="HIPÓTESIS" source="AG-19 Hypothesis & Thesis" lensActive={lensActive} />
          <EpistemicBadge label="SIMULACIÓN / DEMO" source="Chaqueta Geo 2026" lensActive={lensActive} />
        </div>
        <span className="mono" style={{ fontSize: 11, color: 'var(--amber)' }}>
          {trendScore.calibration_disclosure}
        </span>
      </div>

      {/* Exact Literal User-Facing Template (Section 5.2) */}
      <div
        data-epistemic="HIPÓTESIS"
        style={{
          padding: 12,
          background: 'rgba(0, 212, 255, 0.07)',
          border: '1px solid rgba(0, 212, 255, 0.35)',
          borderRadius: 6,
          fontSize: 12.5,
          lineHeight: 1.55,
        }}
      >
        <div className="mono" style={{ fontSize: 10.5, color: 'var(--cyan)', marginBottom: 4 }}>
          COMUNICACIÓN LITERAL AL USUARIO (PLANTILLA OBLIGATORIA PAY MEX)
        </div>
        {hypothesis.user_facing_summary}
      </div>

      {/* Pro / Contra / Validation / Invalidation */}
      <div className="grid-12" style={{ gap: 10 }}>
        <div className="col-span-6 kpi-box">
          <div className="kpi-label" style={{ color: 'var(--emerald)' }}>Argumentos a Favor</div>
          <ul style={{ margin: '6px 0 0 16px', padding: 0, fontSize: 11.5 }}>
            {hypothesis.arguments_pro.map((a) => <li key={a}>{a}</li>)}
          </ul>
        </div>
        <div className="col-span-6 kpi-box">
          <div className="kpi-label" style={{ color: 'var(--amber)' }}>Argumentos en Contra & Contradicciones</div>
          <ul style={{ margin: '6px 0 0 16px', padding: 0, fontSize: 11.5 }}>
            {hypothesis.arguments_contra.map((c) => <li key={c}>{c}</li>)}
            {trendScore.contradictions_detected.map((c) => (
              <li key={c} style={{ color: '#FCA5A5' }}>Contradicción: {c}</li>
            ))}
          </ul>
        </div>
        <div className="col-span-6 kpi-box">
          <div className="kpi-label" style={{ color: 'var(--cyan)' }}>Criterios de Validación</div>
          <ul style={{ margin: '6px 0 0 16px', padding: 0, fontSize: 11.5 }}>
            {hypothesis.validation_criteria.map((v) => <li key={v}>{v}</li>)}
          </ul>
        </div>
        <div className="col-span-6 kpi-box">
          <div className="kpi-label" style={{ color: 'var(--crimson)' }}>Criterios de Invalidación</div>
          <ul style={{ margin: '6px 0 0 16px', padding: 0, fontSize: 11.5 }}>
            {hypothesis.invalidation_criteria.map((inv) => <li key={inv}>{inv}</li>)}
          </ul>
        </div>
      </div>

      <div style={{ padding: 9, background: 'var(--bg-inset)', border: '1px solid var(--border-hairline)', borderRadius: 4, fontSize: 12 }}>
        <strong>Conclusión Auditada:</strong> {hypothesis.conclusion}
      </div>
    </div>
  );
};
