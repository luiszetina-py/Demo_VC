"""Deterministic Trend Momentum Score, Opportunity Score, Comment 8-Cat Engine, & Literal Hypothesis Template."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from app.schemas.entities import (
    Comment,
    CommentCategory,
    CommentIntent,
    EpistemicLabel,
    ProvenanceMeta,
    TrendScore,
)


def compute_trend_momentum_score(
    *,
    product_id: str,
    conversation_growth: float,      # 0..100 (20%)
    comment_purchase_intent: float,  # 0..100 (20%)
    creator_diversity: float,        # 0..100 (15%)
    search_acceleration: float,      # 0..100 (10%)
    marketplace_signals: float,      # 0..100 (10%)
    temporal_persistence: float,     # 0..100 (10%)
    sentiment_reviews: float,        # 0..100 (5%)
    competitive_supply: float,       # 0..100 (5%)
    mexico_market_fit: float,        # 0..100 (5%)
    post_landed_margin_score: float, # 0..100 (15% of opportunity)
    local_demand_score: float,       # 0..100 (10% of opportunity)
    supplier_reliability: float,     # 0..100 (10% of opportunity)
    logistics_viability: float,      # 0..100 (10% of opportunity)
    differentiation_score: float,    # 0..100 (5% of opportunity)
    evidence_freshness_score: float, # 0..100 (5% of opportunity)
    baseline_mentions_avg: float = 120.0,
    observed_mentions: float = 540.0,
    penalties: list[tuple[str, float]] | None = None,
    contradictions: list[str] | None = None,
    insufficient_flags: list[str] | None = None,
    is_demo: bool = True,
) -> TrendScore:
    """
    Exact deterministic implementation of Section 5.2:
    - Trend Momentum Score (0–100):
      20% conv growth + 20% purchase intent + 15% creator diversity +
      10% search accel + 10% marketplace + 10% persistence +
      5% sentiment + 5% competitive supply + 5% MX fit.
    - Product Opportunity Score (0–100):
      20% purchase intent + 15% growth/persistence + 15% post-landed margin +
      10% creator quality/div + 10% local agg demand + 10% supplier reliability +
      10% logistics/customs viability + 5% differentiation + 5% evidence freshness.
    """
    momentum_parts = {
        "crecimiento_conversacion_20pct": round(0.20 * conversation_growth, 2),
        "intencion_compra_comentarios_20pct": round(0.20 * comment_purchase_intent, 2),
        "diversidad_creadores_comunidades_15pct": round(0.15 * creator_diversity, 2),
        "aceleracion_busquedas_10pct": round(0.10 * search_acceleration, 2),
        "senales_marketplace_10pct": round(0.10 * marketplace_signals, 2),
        "persistencia_temporal_10pct": round(0.10 * temporal_persistence, 2),
        "sentimiento_resenas_5pct": round(0.05 * sentiment_reviews, 2),
        "oferta_competitiva_5pct": round(0.05 * competitive_supply, 2),
        "ajuste_mercado_mexicano_5pct": round(0.05 * mexico_market_fit, 2),
    }

    growth_persistence = 0.5 * conversation_growth + 0.5 * temporal_persistence
    opportunity_parts = {
        "intencion_compra_20pct": round(0.20 * comment_purchase_intent, 2),
        "crecimiento_persistencia_15pct": round(0.15 * growth_persistence, 2),
        "margen_post_landed_cost_15pct": round(0.15 * post_landed_margin_score, 2),
        "diversidad_calidad_creadores_10pct": round(0.10 * creator_diversity, 2),
        "demanda_local_agregada_10pct": round(0.10 * local_demand_score, 2),
        "confiabilidad_proveedor_10pct": round(0.10 * supplier_reliability, 2),
        "viabilidad_logistica_aduanal_10pct": round(0.10 * logistics_viability, 2),
        "diferenciacion_saturacion_5pct": round(0.05 * differentiation_score, 2),
        "frescura_evidencia_5pct": round(0.05 * evidence_freshness_score, 2),
    }

    raw_momentum = sum(momentum_parts.values())
    raw_opportunity = sum(opportunity_parts.values())

    penalty_total = sum(p[1] for p in (penalties or []))
    penalty_labels = [f"{p[0]} (-{p[1]:.1f} pts)" for p in (penalties or [])]

    final_momentum = round(max(0.0, min(100.0, raw_momentum - penalty_total * 0.5)), 2)
    final_opportunity = round(max(0.0, min(100.0, raw_opportunity - penalty_total)), 2)

    baseline_mult = round(observed_mentions / max(baseline_mentions_avg, 1.0), 2)

    return TrendScore(
        id=f"score_{product_id}",
        product_id=product_id,
        trend_momentum_score=final_momentum,
        product_opportunity_score=final_opportunity,
        is_calibrated_probability=False,
        momentum_breakdown=momentum_parts,
        opportunity_breakdown=opportunity_parts,
        penalties_applied=penalty_labels,
        contradictions_detected=contradictions or [],
        insufficient_data_flags=insufficient_flags or [],
        baseline_comparison_multiplier=baseline_mult,
        provenance=ProvenanceMeta(
            epistemic_label=(
                EpistemicLabel.SIMULACION_DEMO
                if is_demo
                else EpistemicLabel.ESTIMACION_DEL_MODELO
            ),
            source_name="Deterministic Scoring Engine (AG-16)",
            source_url_or_ref=f"product:{product_id}",
            observed_at=datetime.now(timezone.utc),
            confidence=0.84,
            formula_or_method=(
                "Momentum = 0.20*G + 0.20*I + 0.15*C + 0.10*S + 0.10*M + 0.10*P + 0.05*Sen + 0.05*Sup + 0.05*MX; "
                "Opportunity = 0.20*I + 0.15*GP + 0.15*Margin + 0.10*C + 0.10*Loc + 0.10*Rel + 0.10*Log + 0.05*Dif + 0.05*Ev"
            ),
            is_demo=is_demo,
        ),
    )


def analyze_comments_taxonomy(
    comments: list[Comment], intents: list[CommentIntent]
) -> dict[str, Any]:
    """Aggregate 8 comment categories with deduplication and weekly ratios."""
    intent_by_comment = {ci.comment_id: ci for ci in intents}
    total_raw = len(comments)
    unique_comments = [c for c in comments if not c.is_duplicate]
    duplicates_removed = total_raw - len(unique_comments)

    category_counts: Counter[str] = Counter({cat.value: 0 for cat in CommentCategory})
    weekly_buckets: dict[str, Counter[str]] = defaultdict(Counter)
    price_mentions: list[float] = []

    for c in unique_comments:
        ci = intent_by_comment.get(c.id)
        if not ci:
            continue
        category_counts[ci.category.value] += 1
        weekly_buckets[c.week_bucket]["total"] += 1
        weekly_buckets[c.week_bucket][ci.category.value] += 1
        if ci.extracted_price_mention_mxn:
            price_mentions.append(ci.extracted_price_mention_mxn)

    denom = max(1, len(unique_comments))
    category_ratios = {
        k: round((v / denom) * 100.0, 1) for k, v in category_counts.items()
    }
    weekly_ratios = []
    for week, cnt in sorted(weekly_buckets.items()):
        w_tot = max(1, cnt["total"])
        weekly_ratios.append(
            {
                "week": week,
                "total_unique": cnt["total"],
                "intent_ratio_pct": round((cnt[CommentCategory.INTENCION.value] / w_tot) * 100.0, 1),
                "price_ratio_pct": round((cnt[CommentCategory.PRECIO.value] / w_tot) * 100.0, 1),
                "availability_ratio_pct": round((cnt[CommentCategory.DISPONIBILIDAD.value] / w_tot) * 100.0, 1),
                "dissatisfaction_ratio_pct": round((cnt[CommentCategory.INSATISFACCION.value] / w_tot) * 100.0, 1),
            }
        )

    avg_willingness_mxn = (
        round(sum(price_mentions) / len(price_mentions), 2) if price_mentions else None
    )

    return {
        "total_raw_comments": total_raw,
        "unique_comments": len(unique_comments),
        "duplicates_removed": duplicates_removed,
        "category_counts": dict(category_counts),
        "category_ratios_pct": category_ratios,
        "weekly_ratios": weekly_ratios,
        "avg_price_willingness_mxn": avg_willingness_mxn,
    }


def format_literal_user_hypothesis_text(
    product_name: str,
    reasons: str,
    verified_price_text: str,
    estimated_date_range: str,
) -> str:
    """Exact literal user-facing template required by Section 5.2."""
    return (
        f"Detectamos que {product_name} muestra señales de demanda en México. "
        f"La evidencia apunta a {reasons}. "
        f"Encontramos opciones de abastecimiento en Asia desde {verified_price_text}, "
        f"sujeto a MOQ, calidad, impuestos y logística. "
        f"Pay Mex puede coordinar la compra y entrega. "
        f"La fecha estimada es {estimated_date_range}, no una garantía hasta confirmar inventario, pago y transporte."
    )
