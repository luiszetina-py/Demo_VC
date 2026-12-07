import React from 'react';
import type { EpistemicLabel } from '../types/paymex';

interface EpistemicBadgeProps {
  label: EpistemicLabel | string;
  source?: string;
  formula?: string;
  lensActive?: boolean;
}

const COLOR_CLASS: Record<string, string> = {
  'HECHO OBSERVADO': 'badge-emerald',
  'ESTIMACIÓN DEL MODELO': 'badge-cyan',
  INFERENCIA: 'badge-violet',
  HIPÓTESIS: 'badge-slate',
  'SIMULACIÓN / DEMO': 'badge-amber',
  'PESOS DE VISTA PERSONALIZADA': 'badge-violet',
};

export const EpistemicBadge: React.FC<EpistemicBadgeProps> = ({
  label,
  source,
  formula,
  lensActive,
}) => {
  const cls = COLOR_CLASS[label] ?? 'badge-slate';
  const title = [source ? `Fuente: ${source}` : '', formula ? `Método: ${formula}` : '']
    .filter(Boolean)
    .join(' · ');
  return (
    <span
      className={`badge ${cls}`}
      data-epistemic={label}
      title={title || label}
      style={lensActive ? { boxShadow: '0 0 0 1px currentColor' } : undefined}
    >
      {label}
    </span>
  );
};
