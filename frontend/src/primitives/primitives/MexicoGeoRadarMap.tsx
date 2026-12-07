import React, { useMemo, useState } from 'react';
import { EpistemicBadge } from '../../components/EpistemicBadge';
import type { TrendSignal } from '../../types/paymex';

interface MexicoGeoRadarMapProps {
  signals: TrendSignal[];
  selectedStateCode?: string | null;
  onSelectState?: (code: string | null) => void;
  lensActive?: boolean;
}

interface StateGeoShape {
  code: string;
  points: string;
  labelX: number;
  labelY: number;
  callout?: [number, number]; // optional clean leader line target for compact central states
  small?: boolean;
}

// Accurate equirectangular-blended 32 federal entities SVG topology (viewBox 0 0 820 530)
const MX_32_SHAPES: StateGeoShape[] = [
  { code: 'BC', points: '34,26 84,26 106,80 126,144 92,144 58,92 40,56', labelX: 74, labelY: 78 },
  { code: 'BCS', points: '92,144 126,144 156,192 192,248 202,276 178,280 144,238 110,184', labelX: 146, labelY: 214 },
  { code: 'SON', points: '84,26 168,26 232,48 232,124 214,190 176,174 134,124 106,80', labelX: 170, labelY: 94 },
  { code: 'CHIH', points: '232,48 318,48 358,104 358,176 310,206 254,196 232,146', labelX: 296, labelY: 122 },
  { code: 'COAH', points: '358,104 422,94 452,148 440,218 394,228 358,196', labelX: 404, labelY: 162 },
  { code: 'NL', points: '422,126 462,138 486,192 478,260 448,256 440,218', labelX: 462, labelY: 196 },
  { code: 'TAM', points: '462,138 518,154 522,226 520,290 486,292 478,240', labelX: 500, labelY: 218 },
  { code: 'SIN', points: '214,190 254,196 278,244 312,286 294,300 250,264 220,224', labelX: 256, labelY: 242 },
  { code: 'DGO', points: '254,196 358,176 376,238 350,286 298,280 278,244', labelX: 318, labelY: 232 },
  { code: 'ZAC', points: '358,214 416,222 426,282 396,316 364,304 350,276', labelX: 386, labelY: 266 },
  { code: 'SLP', points: '416,222 478,252 496,304 454,322 426,296', labelX: 454, labelY: 282 },
  { code: 'NAY', points: '294,300 330,286 350,318 342,354 308,348 296,322', labelX: 320, labelY: 322 },
  { code: 'AGS', points: '376,294 404,294 404,318 376,318', labelX: 390, labelY: 306, small: true },
  { code: 'GTO', points: '404,308 446,308 456,342 424,352 400,336', labelX: 426, labelY: 330 },
  { code: 'QRO', points: '446,308 476,310 478,342 454,344', labelX: 462, labelY: 326, small: true },
  { code: 'HGO', points: '476,306 516,312 518,350 478,348', labelX: 498, labelY: 330 },
  { code: 'VER', points: '518,290 546,298 564,356 604,404 590,424 548,392 528,354', labelX: 550, labelY: 356 },
  { code: 'JAL', points: '322,344 374,316 402,336 398,376 352,390 318,374', labelX: 358, labelY: 356 },
  { code: 'COL', points: '332,388 358,386 356,410 330,404', labelX: 308, labelY: 416, callout: [344, 398], small: true },
  { code: 'MICH', points: '358,386 426,356 446,386 422,422 368,418', labelX: 398, labelY: 390 },
  { code: 'MEX', points: '446,352 486,348 492,386 452,392', labelX: 458, labelY: 376 },
  { code: 'CDMX', points: '472,364 490,364 490,382 472,382', labelX: 426, labelY: 348, callout: [481, 373], small: true },
  { code: 'TLAX', points: '498,354 522,354 522,374 498,374', labelX: 544, labelY: 336, callout: [510, 364], small: true },
  { code: 'PUE', points: '492,374 532,356 544,398 518,414 494,396', labelX: 516, labelY: 392 },
  { code: 'MOR', points: '464,386 492,386 492,406 464,406', labelX: 446, labelY: 418, callout: [478, 396], small: true },
  { code: 'GRO', points: '404,418 468,406 498,422 496,458 430,450 392,434', labelX: 448, labelY: 434 },
  { code: 'OAX', points: '498,414 558,400 598,426 592,474 528,472 496,458', labelX: 546, labelY: 444 },
  { code: 'TAB', points: '590,416 654,402 664,428 608,434', labelX: 626, labelY: 418 },
  { code: 'CAMP', points: '654,394 706,346 720,416 664,428', labelX: 688, labelY: 386 },
  { code: 'YUC', points: '690,318 766,304 776,342 710,356', labelX: 734, labelY: 328 },
  { code: 'QROO', points: '766,304 790,318 768,398 720,416 740,348', labelX: 760, labelY: 364 },
  { code: 'CHIS', points: '598,432 664,428 682,472 642,506 594,480', labelX: 634, labelY: 464 },
];

export const MexicoGeoRadarMap: React.FC<MexicoGeoRadarMapProps> = ({
  signals,
  selectedStateCode,
  onSelectState,
  lensActive,
}) => {
  const [internalSel, setInternalSel] = useState<string>('CDMX');
  const [hoveredCode, setHoveredCode] = useState<string | null>(null);
  const [preciseConsent, setPreciseConsent] = useState<boolean>(false);
  const [signalFilter, setSignalFilter] = useState<string>('ALL');

  const activeCode = selectedStateCode ?? internalSel;

  const filteredSignals = useMemo(() => {
    if (signalFilter === 'ALL') return signals;
    return signals.filter((s) => s.signal_type === signalFilter);
  }, [signals, signalFilter]);

  const byCode = useMemo(() => {
    const map = new Map<string, TrendSignal>();
    signals.forEach((s) => map.set(s.state_code, s));
    return map;
  }, [signals]);

  const activeSig = byCode.get(activeCode) ?? signals[0];
  const hoveredSig = hoveredCode ? byCode.get(hoveredCode) ?? null : null;
  const maxMentions = useMemo(
    () => Math.max(1, ...signals.map((s) => s.mentions_count)),
    [signals],
  );

  const handleSelect = (code: string) => {
    setInternalSel(code);
    onSelectState?.(code);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {/* Privacy & Epistemic Controls Header */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 8,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <EpistemicBadge
            label="SIMULACIÓN / DEMO"
            source="Geo-Demand Intelligence MX (32 Entidades)"
            lensActive={lensActive}
          />
          <select
            className="select"
            style={{ width: 'auto', minWidth: 165 }}
            aria-label="Selector manual de estado México"
            value={activeCode}
            onChange={(e) => handleSelect(e.target.value)}
          >
            {signals.map((s) => (
              <option key={s.state_code} value={s.state_code}>
                {s.state_name} ({s.state_code}) — {s.mentions_count} menc.
              </option>
            ))}
          </select>
          <select
            className="select"
            style={{ width: 'auto' }}
            aria-label="Filtrar por tipo de señal"
            value={signalFilter}
            onChange={(e) => setSignalFilter(e.target.value)}
          >
            <option value="ALL">Todas las señales (32 estados)</option>
            <option value="compra_reportada">Compra reportada</option>
            <option value="intencion_inferida">Intención inferida</option>
            <option value="promocion_observada">Promoción observada</option>
          </select>
        </div>

        <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: 'var(--text-secondary)', cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={preciseConsent}
            onChange={(e) => setPreciseConsent(e.target.checked)}
          />
          Consentimiento explícito ubicación exacta (desactivado por defecto)
        </label>
      </div>

      {/* 32-State Geographic Choropleth SVG Map + State Detail */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 1.55fr) minmax(0, 1fr)',
          gap: 12,
        }}
      >
        <div
          style={{
            position: 'relative',
            background: 'radial-gradient(circle at 48% 45%, rgba(0, 212, 255, 0.06), #050914 76%)',
            border: '1px solid var(--border-hairline)',
            borderRadius: 6,
            padding: '10px 12px',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6, flexWrap: 'wrap', gap: 6 }}>
            <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
              Coropleta Geográfica República Mexicana · 32 entidades (clic para auditar sesgo &amp; señal)
            </span>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 10 }} className="mono">
              <span style={{ color: 'var(--text-muted)' }}>Baja</span>
              <span style={{ width: 68, height: 8, borderRadius: 2, background: 'linear-gradient(90deg, rgba(0,212,255,0.14), rgba(0,212,255,0.72), rgba(16,185,129,0.88))', border: '1px solid rgba(148,163,184,0.25)' }} />
              <span style={{ color: '#6EE7B7' }}>Alta Intensidad</span>
            </div>
          </div>

          <svg
            viewBox="0 0 820 530"
            role="img"
            aria-label="Mapa geográfico interactivo de 32 estados de México"
            style={{ width: '100%', height: 'auto', maxHeight: 390, display: 'block' }}
          >
            <defs>
              <pattern id="mxGrid" width="40" height="40" patternUnits="userSpaceOnUse">
                <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(148,163,184,0.06)" strokeWidth="1" />
              </pattern>
            </defs>
            <rect width="820" height="530" fill="url(#mxGrid)" rx="6" />

            {MX_32_SHAPES.map((shape) => {
              const sig = byCode.get(shape.code);
              const intensity = sig ? Math.max(0.14, sig.mentions_count / maxMentions) : 0.14;
              const isSelected = shape.code === activeCode;
              const isHovered = shape.code === hoveredCode;
              const isMatched = sig ? filteredSignals.some((f) => f.state_code === sig.state_code) : true;

              const fillColor = !isMatched
                ? 'rgba(15, 23, 42, 0.45)'
                : intensity > 0.65
                  ? `rgba(16, 185, 129, ${(0.28 + intensity * 0.48).toFixed(2)})`
                  : `rgba(0, 212, 255, ${(0.14 + intensity * 0.48).toFixed(2)})`;

              return (
                <g
                  key={shape.code}
                  style={{ cursor: 'pointer', opacity: isMatched ? 1 : 0.35 }}
                  onClick={() => handleSelect(shape.code)}
                  onMouseEnter={() => setHoveredCode(shape.code)}
                  onMouseLeave={() => setHoveredCode(null)}
                >
                  <polygon
                    points={shape.points}
                    fill={fillColor}
                    stroke={isSelected ? '#38BDF8' : isHovered ? '#E0F2FE' : 'rgba(148,163,184,0.34)'}
                    strokeWidth={isSelected ? 2.4 : isHovered ? 1.8 : 1.0}
                    strokeLinejoin="round"
                  />
                  {shape.callout && (
                    <line
                      x1={shape.callout[0]}
                      y1={shape.callout[1]}
                      x2={shape.labelX}
                      y2={shape.labelY}
                      stroke="rgba(186,230,253,0.55)"
                      strokeWidth={0.9}
                    />
                  )}
                  <text
                    x={shape.labelX}
                    y={shape.labelY}
                    textAnchor="middle"
                    dominantBaseline="central"
                    fill={isSelected ? '#FFFFFF' : '#E2E8F0'}
                    fontSize={shape.small ? 9.5 : 10.5}
                    fontWeight={isSelected ? 700 : 600}
                    fontFamily="JetBrains Mono, monospace"
                    style={{ pointerEvents: 'none', textShadow: '0 1px 2px #020617' }}
                  >
                    {shape.code}
                  </text>
                </g>
              );
            })}
          </svg>

          {hoveredSig && (
            <div
              className="mono"
              style={{
                position: 'absolute',
                left: 14,
                bottom: 12,
                padding: '5px 9px',
                background: 'rgba(8, 13, 26, 0.94)',
                border: '1px solid var(--cyan)',
                borderRadius: 4,
                fontSize: 11,
                pointerEvents: 'none',
              }}
            >
              <strong>{hoveredSig.state_name}</strong> ({hoveredSig.state_code}): {hoveredSig.mentions_count.toLocaleString()} menc. · +{hoveredSig.growth_pct_7d.toFixed(1)}% 7d
            </div>
          )}
        </div>

        {/* Selected State Detail & Sampling Bias Card */}
        {activeSig && (
          <div
            style={{
              background: 'var(--bg-inset)',
              border: '1px solid var(--border-hairline)',
              borderRadius: 6,
              padding: 12,
              display: 'flex',
              flexDirection: 'column',
              gap: 8,
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ fontWeight: 700, fontSize: 14 }}>
                  {activeSig.state_name} ({activeSig.state_code})
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                  {preciseConsent && activeSig.city
                    ? `Zona urbana habilitada: ${activeSig.city}`
                    : 'Agregación estatal anónima (sin geolocalización precisa)'}
                </div>
              </div>
              <span className="badge badge-cyan">{activeSig.signal_type}</span>
            </div>

            <div className="kpi-strip">
              <div className="kpi-box">
                <div className="kpi-label">Menciones (DEMO)</div>
                <div className="kpi-value">{activeSig.mentions_count.toLocaleString()}</div>
              </div>
              <div className="kpi-box">
                <div className="kpi-label">Crecimiento 7d</div>
                <div className="kpi-value" style={{ color: 'var(--emerald)' }}>
                  +{activeSig.growth_pct_7d.toFixed(1)}%
                </div>
              </div>
              <div className="kpi-box">
                <div className="kpi-label">Cobertura Muestreo</div>
                <div className="kpi-value">{activeSig.sampling_coverage_pct.toFixed(1)}%</div>
              </div>
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
              {activeSig.hashtags.map((h) => (
                <span key={h} className="badge badge-slate">{h}</span>
              ))}
            </div>

            <div
              style={{
                padding: 8,
                borderRadius: 4,
                background: 'rgba(245, 158, 11, 0.08)',
                border: '1px solid rgba(245, 158, 11, 0.25)',
                fontSize: 11,
                color: '#FDE68A',
              }}
            >
              <strong>Sesgo &amp; Privacidad:</strong> {activeSig.sampling_bias_note}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
