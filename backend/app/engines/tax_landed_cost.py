"""Deterministic Mexico Import Tax (MX-SAT-LIGIE-2026.1) & Landed Cost Matrix Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.schemas.entities import (
    EpistemicLabel,
    Incoterm,
    LandedCostEstimate,
    LogisticsQuote,
    Product,
    ProvenanceMeta,
    SupplierQuote,
)

TAX_ENGINE_VERSION = "MX-SAT-LIGIE-2026.1"


def resolve_tier_unit_price_usd(quote: SupplierQuote, quantity: int) -> float:
    """Resolve exact tier unit price in USD for the requested quantity."""
    if not quote.price_tiers:
        return round(quote.unit_price_usd, 4)
    selected = quote.unit_price_usd
    for tier in sorted(quote.price_tiers, key=lambda t: t.min_qty):
        if quantity >= tier.min_qty and (tier.max_qty is None or quantity <= tier.max_qty):
            selected = tier.unit_price_usd
    return round(selected, 4)


def normalize_quote_to_fob_usd(
    quote: SupplierQuote, quantity: int
) -> tuple[float, str]:
    """Rule #5.1.5: Never compare EXW/FOB/CIF/DDP as equivalent; normalize to FOB equivalent."""
    base_unit = resolve_tier_unit_price_usd(quote, quantity)
    if quote.incoterm == Incoterm.FOB:
        return base_unit, "Cotización FOB nativa; sin ajuste de puerto de origen."
    if quote.incoterm == Incoterm.EXW:
        # Origin inland trucking + export customs clearance allocated per unit
        origin_handling_per_unit = round((195.0 / max(quantity, 1)) + 0.35, 4)
        fob_eq = round(base_unit + origin_handling_per_unit, 4)
        return (
            fob_eq,
            f"EXW normalizado a FOB (+${origin_handling_per_unit:.2f} USD/u de flete interno Asia + despacho exportación).",
        )
    if quote.incoterm == Incoterm.CIF:
        # Strip estimated ocean freight+insurance (~$1.65/u) to compare merchandise FOB base
        freight_est = round((260.0 / max(quantity, 1)) + 0.85, 4)
        fob_eq = round(max(1.0, base_unit - freight_est), 4)
        return (
            fob_eq,
            f"CIF normalizado a FOB (-${freight_est:.2f} USD/u flete/seguro internacional incluido en CIF).",
        )
    # DDP
    ddp_overhead = round((480.0 / max(quantity, 1)) + 4.90, 4)
    fob_eq = round(max(1.0, base_unit - ddp_overhead), 4)
    return (
        fob_eq,
        f"DDP normalizado a FOB (-${ddp_overhead:.2f} USD/u de flete, aranceles e IVA incluidos en DDP).",
    )


def calculate_landed_cost(
    product: Product,
    quote: SupplierQuote,
    logistics: LogisticsQuote,
    quantity: int,
    fx_rate_usd_mxn: float = 19.85,
    igi_rate_pct: float = 15.0,
    iva_rate_pct: float = 16.0,
    freight_multiplier: float = 1.0,
    retail_price_override_mxn: Optional[float] = None,
    samples_usd: float = 120.0,
    inspection_usd: float = 180.0,
    packaging_usd_per_unit: float = 0.42,
    customs_broker_mxn: float = 4200.0,
    warehousing_mxn: float = 1850.0,
    last_mile_mxn_per_unit: float = 68.0,
    platform_fee_pct: float = 0.035,
    fx_buffer_pct: float = 0.02,
    contingency_pct: float = 0.025,
    is_demo: bool = True,
) -> LandedCostEstimate:
    """Deterministic Landed Cost breakdown with all 16 mandatory items."""
    qty = max(1, int(quantity))
    fob_unit_usd, _ = normalize_quote_to_fob_usd(quote, qty)
    retail_mxn = float(retail_price_override_mxn or product.local_retail_price_mxn)

    merchandise_usd = fob_unit_usd * qty
    merchandise_mxn = round(merchandise_usd * fx_rate_usd_mxn, 2)
    samples_mxn = round(samples_usd * fx_rate_usd_mxn, 2)
    inspection_mxn = round(inspection_usd * fx_rate_usd_mxn, 2)
    packaging_mxn = round(packaging_usd_per_unit * qty * fx_rate_usd_mxn, 2)

    # Scale freight gently with quantity above 300 baseline
    qty_scale = max(0.65, (qty / 300.0) ** 0.72)
    freight_usd = logistics.freight_usd * qty_scale * freight_multiplier
    international_freight_mxn = round(freight_usd * fx_rate_usd_mxn, 2)
    insurance_usd = max(logistics.insurance_usd, merchandise_usd * 0.008)
    insurance_mxn = round(insurance_usd * fx_rate_usd_mxn, 2)

    # Mexican Customs Valuation Base (Valor en Aduana = Mercancía + Flete Int + Seguro + Embalaje)
    customs_value_mxn = (
        merchandise_mxn + packaging_mxn + international_freight_mxn + insurance_mxn
    )

    igi_tariff_mxn = round(customs_value_mxn * (igi_rate_pct / 100.0), 2)
    # DTA (Derecho de Trámite Aduanero): 8 al millar (0.008) with minimum ~425 MXN
    dta_mxn = round(max(425.0, customs_value_mxn * 0.008), 2)
    # IVA de importación (16% sobre Valor en Aduana + IGI + DTA)
    iva_base_mxn = customs_value_mxn + igi_tariff_mxn + dta_mxn
    iva_mxn = round(iva_base_mxn * (iva_rate_pct / 100.0), 2)

    last_mile_mxn = round(last_mile_mxn_per_unit * qty, 2)
    gross_revenue_mxn = retail_mxn * qty
    platform_and_payment_fees_mxn = round(gross_revenue_mxn * platform_fee_pct, 2)
    fx_buffer_mxn = round((merchandise_mxn + international_freight_mxn) * fx_buffer_pct, 2)
    subtotal_pre_contingency = (
        merchandise_mxn
        + samples_mxn
        + inspection_mxn
        + packaging_mxn
        + international_freight_mxn
        + insurance_mxn
        + igi_tariff_mxn
        + dta_mxn
        + iva_mxn
        + customs_broker_mxn
        + warehousing_mxn
        + last_mile_mxn
        + platform_and_payment_fees_mxn
        + fx_buffer_mxn
    )
    contingency_mxn = round(subtotal_pre_contingency * contingency_pct, 2)
    total_landed_cost_mxn = round(subtotal_pre_contingency + contingency_mxn, 2)
    unit_landed_cost_mxn = round(total_landed_cost_mxn / qty, 2)

    # Gross margin vs Merchandise+Freight+Tariffs; Net margin vs full Total Landed Cost
    direct_import_unit = (
        merchandise_mxn
        + international_freight_mxn
        + insurance_mxn
        + igi_tariff_mxn
        + dta_mxn
        + iva_mxn
    ) / qty
    gross_margin_mxn = round(retail_mxn - direct_import_unit, 2)
    gross_margin_pct = round((gross_margin_mxn / retail_mxn) * 100.0, 2)
    net_margin_mxn = round(retail_mxn - unit_landed_cost_mxn, 2)
    net_margin_pct = round((net_margin_mxn / retail_mxn) * 100.0, 2)

    unknown_critical: list[str] = []
    if not logistics.is_confirmed_quote:
        unknown_critical.append("Cotización logística internacional no confirmada")
    if quote.quote_status.value == "cotización pendiente":
        unknown_critical.append("Cotización de proveedor pendiente de confirmación")
    if not quote.inventory_confirmed:
        unknown_critical.append("Disponibilidad de inventario en origen por confirmar")

    is_confirmed = len(unknown_critical) == 0

    return LandedCostEstimate(
        id=f"lc_{quote.id}_{logistics.mode}_{qty}",
        product_id=product.id,
        supplier_id=quote.supplier_id,
        quote_id=quote.id,
        quantity=qty,
        incoterm_source=quote.incoterm,
        fx_rate_usd_mxn=round(fx_rate_usd_mxn, 4),
        tax_engine_version=TAX_ENGINE_VERSION,
        merchandise_mxn=merchandise_mxn,
        samples_mxn=samples_mxn,
        inspection_mxn=inspection_mxn,
        packaging_mxn=packaging_mxn,
        international_freight_mxn=international_freight_mxn,
        insurance_mxn=insurance_mxn,
        igi_tariff_mxn=igi_tariff_mxn,
        igi_rate_pct=igi_rate_pct,
        dta_mxn=dta_mxn,
        iva_mxn=iva_mxn,
        iva_rate_pct=iva_rate_pct,
        customs_broker_mxn=round(customs_broker_mxn, 2),
        warehousing_mxn=round(warehousing_mxn, 2),
        last_mile_mxn=last_mile_mxn,
        platform_and_payment_fees_mxn=platform_and_payment_fees_mxn,
        fx_buffer_mxn=fx_buffer_mxn,
        contingency_mxn=contingency_mxn,
        total_landed_cost_mxn=total_landed_cost_mxn,
        unit_landed_cost_mxn=unit_landed_cost_mxn,
        estimated_retail_price_mxn=round(retail_mxn, 2),
        gross_margin_mxn=gross_margin_mxn,
        gross_margin_pct=gross_margin_pct,
        net_margin_mxn=net_margin_mxn,
        net_margin_pct=net_margin_pct,
        is_cost_confirmed=is_confirmed,
        unknown_critical_costs=unknown_critical,
        provenance=ProvenanceMeta(
            epistemic_label=(
                EpistemicLabel.SIMULACION_DEMO
                if is_demo
                else EpistemicLabel.ESTIMACION_DEL_MODELO
            ),
            source_name=f"Deterministic Tax Engine ({TAX_ENGINE_VERSION})",
            source_url_or_ref=f"quote:{quote.id}|logistics:{logistics.id}",
            observed_at=datetime.now(timezone.utc),
            confidence=0.92 if is_confirmed else 0.64,
            formula_or_method=(
                "ValorAduana = FOB_Norm + Embalaje + Flete + Seguro; "
                "IGI = ValorAduana * rate; DTA = max(425, 0.008*ValorAduana); "
                "IVA = 16%*(ValorAduana + IGI + DTA); Total = Σ16 rubros."
            ),
            is_demo=is_demo,
        ),
    )
