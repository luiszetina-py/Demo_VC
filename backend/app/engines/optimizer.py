"""Multi-Objective Transaction Optimizer, Pareto Frontier, Monte Carlo & BUY/WAIT/NEGOTIATE Policy."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import numpy as np

from app.engines.delivery_gate import evaluate_delivery_promise
from app.engines.tax_landed_cost import calculate_landed_cost
from app.schemas.api import MonteCarloSummary, ParetoPoint, PolicyRecommendation
from app.schemas.entities import (
    DeliveryEstimate,
    LandedCostEstimate,
    LogisticsQuote,
    PolicyAction,
    Product,
    Supplier,
    SupplierQuote,
    SupplierVerification,
)


def compute_pareto_frontier(
    product: Product,
    suppliers: list[Supplier],
    verifications: dict[str, SupplierVerification],
    quotes: list[SupplierQuote],
    logistics_quotes: list[LogisticsQuote],
    quantities: list[int] | None = None,
    fx_rate_usd_mxn: float = 19.85,
    igi_rate_pct: float = 15.0,
    lambda_default_risk: float = 140.0,
    lambda_delay: float = 14.5,
    lambda_capital: float = 0.045,
    lambda_quality: float = 95.0,
) -> list[ParetoPoint]:
    """
    Evaluate candidate plans across (supplier, quote, logistics, quantity) using:
      min ExpectedTotalCost + λ1(DefaultRisk) + λ2(ExpectedDelay) + λ3(CapitalCost) + λ4(QualityCost)
    and mark the non-dominated Pareto Frontier on (unit_landed_cost_mxn, total_days_max, risk_score).
    """
    qty_list = quantities or [150, 300, 600]
    sup_map = {s.id: s for s in suppliers}
    points: list[ParetoPoint] = []

    for q in quotes:
        sup = sup_map.get(q.supplier_id)
        if not sup:
            continue
        kyc = verifications.get(q.supplier_id)
        kyc_penalty = 0.25 if (not kyc or kyc.kyc_status != "verificado") else 0.0
        for logi in logistics_quotes:
            if logi.supplier_id != q.supplier_id:
                continue
            for qty in qty_list:
                if qty < q.moq:
                    continue
                lc = calculate_landed_cost(
                    product=product,
                    quote=q,
                    logistics=logi,
                    quantity=qty,
                    fx_rate_usd_mxn=fx_rate_usd_mxn,
                    igi_rate_pct=igi_rate_pct,
                )
                deliv = evaluate_delivery_promise(product.id, q, logi)

                default_risk = max(
                    0.02,
                    (100.0 - sup.on_time_rate_pct) / 100.0 + kyc_penalty,
                )
                quality_risk = max(0.01, sup.defect_rate_reported_pct / 100.0)
                risk_score = round(min(100.0, (default_risk * 55.0 + quality_risk * 45.0) * 100.0 / 2.0), 2)

                expected_delay_days = max(0.0, float(deliv.total_days_max - 24))
                capital_cost_unit = lc.unit_landed_cost_mxn * lambda_capital * (deliv.total_days_max / 30.0)
                obj = round(
                    lc.unit_landed_cost_mxn
                    + lambda_default_risk * default_risk
                    + lambda_delay * expected_delay_days
                    + capital_cost_unit
                    + lambda_quality * quality_risk,
                    2,
                )

                points.append(
                    ParetoPoint(
                        id=f"pt_{q.supplier_id}_{logi.mode}_{qty}",
                        label=f"{sup.name.split('[')[0].strip()} · {logi.mode} · {qty}u",
                        supplier_id=sup.id,
                        logistics_mode=logi.mode,
                        incoterm=q.incoterm,
                        quantity=qty,
                        unit_landed_cost_mxn=lc.unit_landed_cost_mxn,
                        total_days_max=deliv.total_days_max,
                        risk_score=risk_score,
                        net_margin_pct=lc.net_margin_pct,
                        objective_value=obj,
                        is_pareto_optimal=True,
                        under_30_days_eligible=deliv.under_30_days_eligible,
                    )
                )

    # Non-dominated filter: A dominates B if A <= B in cost, days, risk and < in at least one
    for i, p in enumerate(points):
        dominated = False
        for j, o in enumerate(points):
            if i == j:
                continue
            if (
                o.unit_landed_cost_mxn <= p.unit_landed_cost_mxn
                and o.total_days_max <= p.total_days_max
                and o.risk_score <= p.risk_score
                and (
                    o.unit_landed_cost_mxn < p.unit_landed_cost_mxn
                    or o.total_days_max < p.total_days_max
                    or o.risk_score < p.risk_score
                )
            ):
                dominated = True
                break
        p.is_pareto_optimal = not dominated

    return sorted(points, key=lambda pt: pt.objective_value)


def run_monte_carlo_landed_cost(
    base_landed: LandedCostEstimate,
    base_delivery: DeliveryEstimate,
    trials: int = 500,
    seed: int = 202604,
) -> MonteCarloSummary:
    """Deterministic-seed Monte Carlo simulation over FX, freight, customs delay & defect shocks."""
    rng = np.random.default_rng(seed)
    n = max(100, min(trials, 3000))

    # FX volatility (~3.2% std), freight variance (~8% std), tariff/fee slippage (~2% std)
    fx_shocks = rng.normal(1.0, 0.032, n)
    freight_shocks = rng.lognormal(mean=0.0, sigma=0.09, size=n)
    customs_delay_days = rng.integers(0, 6, size=n)
    defect_rate = np.clip(rng.normal(0.022, 0.008, n), 0.005, 0.08)

    qty = float(base_landed.quantity)
    merch_unit = base_landed.merchandise_mxn / qty
    freight_unit = base_landed.international_freight_mxn / qty
    fixed_other_unit = (
        base_landed.total_landed_cost_mxn
        - base_landed.merchandise_mxn
        - base_landed.international_freight_mxn
    ) / qty

    sim_units = (
        merch_unit * fx_shocks
        + freight_unit * fx_shocks * freight_shocks
        + fixed_other_unit
    ) * (1.0 + defect_rate * 0.6)

    retail = base_landed.estimated_retail_price_mxn
    sim_margins_pct = ((retail - sim_units) / retail) * 100.0
    sim_days = base_delivery.total_days_max + customs_delay_days

    counts, edges = np.histogram(sim_margins_pct, bins=10)
    bins = [
        {
            "range_label": f"{edges[i]:.1f}%–{edges[i+1]:.1f}%",
            "midpoint": round(float((edges[i] + edges[i + 1]) / 2.0), 1),
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]

    return MonteCarloSummary(
        trials=n,
        p10_unit_landed_mxn=round(float(np.percentile(sim_units, 10)), 2),
        p50_unit_landed_mxn=round(float(np.percentile(sim_units, 50)), 2),
        p90_unit_landed_mxn=round(float(np.percentile(sim_units, 90)), 2),
        p10_net_margin_pct=round(float(np.percentile(sim_margins_pct, 10)), 2),
        p50_net_margin_pct=round(float(np.percentile(sim_margins_pct, 50)), 2),
        p90_net_margin_pct=round(float(np.percentile(sim_margins_pct, 90)), 2),
        prob_under_30_days=round(
            float(
                np.mean(sim_days < 30)
                if base_delivery.under_30_days_eligible
                else 0.0
            ),
            3,
        ),
        prob_positive_margin=round(float(np.mean(sim_margins_pct > 0.0)), 3),
        histogram_bins=bins,
    )


def evaluate_buy_wait_negotiate(
    product: Product,
    supplier: Supplier,
    verification: SupplierVerification,
    quote: SupplierQuote,
    landed: LandedCostEstimate,
    delivery: DeliveryEstimate,
    budget_mxn: float = 350000.0,
    min_margin_threshold_pct: float = 18.0,
    available_capital_mxn: float = 400000.0,
    regulatory_critical_uncertainty: bool = False,
    evidence_freshness_hours: float = 6.0,
    mc_summary: Optional[MonteCarloSummary] = None,
) -> PolicyRecommendation:
    """
    Section 5.1.4 Policy BUY / WAIT / NEGOTIATE with 6 actions & hard blocking rules:
      - Incomplete KYC -> BLOCK (WAIT / CHANGE SUPPLIER)
      - Beneficiary change without enhanced verification -> BLOCK (WAIT)
      - Critical unknown costs -> BLOCK (WAIT / NEGOTIATE)
      - Margin < threshold -> NEGOTIATE / CHANGE QUANTITY / DO NOT BUY
      - Critical regulatory uncertainty -> DO NOT BUY / WAIT
    """
    hard_blocks: list[str] = []
    missing_data: list[str] = list(landed.unknown_critical_costs) + list(
        delivery.missing_evidence
    )
    risks: list[str] = []

    if verification.kyc_status != "verificado":
        hard_blocks.append(f"KYC de proveedor incompleto ({verification.kyc_status})")
    if verification.beneficiary_change_flagged or not verification.beneficiary_account_verified:
        hard_blocks.append("Cambio de beneficiario/cuenta bancaria sin verificación reforzada")
    if landed.unknown_critical_costs:
        hard_blocks.append("Costos críticos desconocidos en Landed Cost")
    if landed.net_margin_pct < min_margin_threshold_pct:
        hard_blocks.append(
            f"Margen neto ({landed.net_margin_pct:.1f}%) debajo del umbral mínimo ({min_margin_threshold_pct:.1f}%)"
        )
    if regulatory_critical_uncertainty or product.is_ip_restricted or not supplier.ip_compliance_clear:
        hard_blocks.append("Incertidumbre regulatoria crítica o restricción de propiedad intelectual")
    if evidence_freshness_hours > 72:
        risks.append(f"Frescura de evidencia envejecida ({evidence_freshness_hours:.0f}h)")

    if landed.total_landed_cost_mxn > available_capital_mxn or landed.total_landed_cost_mxn > budget_mxn:
        risks.append(
            f"Capital requerido (${landed.total_landed_cost_mxn:,.0f} MXN) excede presupuesto/liquidez"
        )
    if not delivery.under_30_days_eligible:
        risks.append("Plazo <30 días NO elegible (marcado como 'por confirmar')")
    if supplier.defect_rate_reported_pct > 2.5:
        risks.append(f"Tasa histórica de defectos {supplier.defect_rate_reported_pct:.1f}% requiere inspección AQL")

    # Determine deterministic action
    if product.is_ip_restricted or not supplier.ip_compliance_clear or regulatory_critical_uncertainty:
        action = PolicyAction.DO_NOT_BUY
        primary_reason = "Bloqueo duro por riesgo regulatorio o cumplimiento de propiedad intelectual."
        best_alt = "Descartar SKU o sustituir por diseño genérico libre de restricciones IP."
    elif verification.beneficiary_change_flagged or not verification.beneficiary_account_verified:
        action = PolicyAction.WAIT
        primary_reason = "Bloqueo duro antifraude: cuenta beneficiaria sin verificación reforzada."
        best_alt = "Validar cuenta corporativa vía KYC dual antes de liberar anticipo."
    elif verification.kyc_status != "verificado":
        action = PolicyAction.CHANGE_SUPPLIER
        primary_reason = f"KYC incompleto en {supplier.name}; prohibido emitir orden de compra."
        best_alt = "Cambiar a proveedor con KYC completo (Shenzhen Vertex Apparel Tech [Demo])."
    elif landed.total_landed_cost_mxn > available_capital_mxn:
        action = PolicyAction.CHANGE_QUANTITY
        primary_reason = "El monto total excede el capital asignado; ajustar lote hacia MOQ óptimo."
        best_alt = f"Reducir cantidad al MOQ mínimo ({quote.moq} u) para preservar liquidez."
    elif landed.net_margin_pct < min_margin_threshold_pct:
        if landed.net_margin_pct < 8.0:
            action = PolicyAction.DO_NOT_BUY
            primary_reason = f"Margen neto insuficiente ({landed.net_margin_pct:.1f}%) tras impuestos y logística."
            best_alt = "Buscar proveedor alternativo o aumentar precio retail objetivo."
        else:
            action = PolicyAction.NEGOTIATE
            primary_reason = (
                f"Margen neto ({landed.net_margin_pct:.1f}%) por debajo del objetivo ({min_margin_threshold_pct:.1f}%); "
                "negociar escalón FOB o flete consolidado."
            )
            best_alt = "Solicitar descuento de -7% por volumen 500u o consolidación aérea."
    elif landed.unknown_critical_costs or not delivery.under_30_days_eligible:
        action = PolicyAction.NEGOTIATE
        primary_reason = "Pendiente confirmar evidencia logística/plazo para habilitar promesa firme sin riesgo."
        best_alt = "Confirmar cotización de agente de carga vigente y bloque de inventario antes de aprobar pago."
    else:
        action = PolicyAction.BUY_NOW
        primary_reason = (
            f"Cumple KYC verificado, margen neto positivo ({landed.net_margin_pct:.1f}%), "
            f"costos confirmados y plazo validado ({delivery.total_days_min}–{delivery.total_days_max} días)."
        )
        best_alt = "Negociar -4% adicional en segundo lote tras validar muestra piloto."

    low_m = mc_summary.p10_net_margin_pct if mc_summary else round(landed.net_margin_pct - 5.2, 2)
    mid_m = mc_summary.p50_net_margin_pct if mc_summary else landed.net_margin_pct
    high_m = mc_summary.p90_net_margin_pct if mc_summary else round(landed.net_margin_pct + 4.1, 2)

    return PolicyRecommendation(
        action=action,
        primary_reason=primary_reason,
        best_alternative=best_alt,
        expected_total_cost_mxn=landed.total_landed_cost_mxn,
        expected_margin_pct_low=low_m,
        expected_margin_pct_mid=mid_m,
        expected_margin_pct_high=high_m,
        key_risks=risks or ["Variación cambiaria USD/MXN y revisión aleatoria en aduana."],
        quote_valid_until=quote.valid_until.isoformat(),
        confidence=0.86 if not hard_blocks else 0.94,
        missing_data=missing_data,
        change_conditions=[
            f"Cambia a WAIT/DO NOT BUY si FX supera {landed.fx_rate_usd_mxn * 1.09:.2f} MXN/USD.",
            f"Cambia a NEGOTIATE si margen neto cae debajo de {min_margin_threshold_pct:.1f}%.",
            "Cambia a BUY NOW solo si los 6 puntos de evidencia de entrega y KYC están en VERDE.",
        ],
        hard_blocks_triggered=hard_blocks,
    )
