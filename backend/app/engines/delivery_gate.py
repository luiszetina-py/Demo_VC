"""Strict <30 Days Delivery Gate Engine (Rule #3 — Immutable Invariant)."""

from __future__ import annotations

from datetime import datetime, timezone

from app.schemas.entities import (
    DeliveryEstimate,
    EpistemicLabel,
    LogisticsQuote,
    ProvenanceMeta,
    SupplierQuote,
)


def evaluate_delivery_promise(
    product_id: str,
    quote: SupplierQuote,
    logistics: LogisticsQuote,
    now_utc: datetime | None = None,
    is_demo: bool = True,
) -> DeliveryEstimate:
    """
    Rule #3:
    NEVER promise '<30 días' universally.
    Only emit 'entrega estimada menor a 30 días' when ALL verifiable evidence exists:
      1. Confirmed supplier inventory
      2. Confirmed supplier production/dispatch capacity
      3. Valid confirmed logistics quote (not expired)
      4. Viable logistics route
      5. Preparation + Customs clearance accounted for
      6. Last-mile delivery accounted for
      AND total_days_max < 30.
    In every other case, display real calculated range and 'por confirmar'.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    quote_not_expired = quote.valid_until > ref_now
    logistics_not_expired = logistics.quote_valid_until > ref_now

    total_min = (
        quote.production_lead_days_min
        + logistics.prep_days
        + logistics.transit_days_min
        + logistics.customs_days_min
        + logistics.last_mile_days_min
    )
    total_max = (
        quote.production_lead_days_max
        + logistics.prep_days
        + logistics.transit_days_max
        + logistics.customs_days_max
        + logistics.last_mile_days_max
    )

    checklist = {
        "supplier_inventory_confirmed": bool(quote.inventory_confirmed),
        "supplier_capacity_confirmed": bool(quote.capacity_confirmed),
        "supplier_quote_valid": bool(quote_not_expired),
        "logistics_quote_confirmed_valid": bool(
            logistics.is_confirmed_quote and logistics_not_expired
        ),
        "route_viable": bool(logistics.route_viable),
        "prep_customs_last_mile_accounted": bool(
            logistics.prep_days >= 0
            and logistics.customs_days_max > 0
            and logistics.last_mile_days_max > 0
        ),
    }

    missing: list[str] = []
    if not checklist["supplier_inventory_confirmed"]:
        missing.append("Inventario disponible del proveedor sin confirmar")
    if not checklist["supplier_capacity_confirmed"]:
        missing.append("Capacidad de producción/despacho del proveedor sin confirmar")
    if not checklist["supplier_quote_valid"]:
        missing.append("Cotización del proveedor expirada")
    if not checklist["logistics_quote_confirmed_valid"]:
        missing.append("Cotización logística vigente no confirmada")
    if not checklist["route_viable"]:
        missing.append("Ruta logística internacional no viable actualmente")
    if not checklist["prep_customs_last_mile_accounted"]:
        missing.append("Desglose de preparación, aduana o última milla incompleto")
    if total_max >= 30:
        missing.append(
            f"Plazo máximo calculado ({total_max} días) supera o iguala el umbral estricto de 30 días"
        )

    eligible = all(checklist.values()) and total_max < 30

    if eligible:
        promise_text = (
            f"Entrega estimada menor a 30 días ({total_min}–{total_max} días naturales); "
            "sujeta a ejecución sin incidencias aduaneras."
        )
        status = "confirmado_elegible_lt30d"
    else:
        promise_text = (
            f"Rango estimado real: {total_min}–{total_max} días · estado: por confirmar "
            f"(bloqueo compuerta <30 días: {missing[0] if missing else 'evidencia incompleta'})."
        )
        status = "por confirmar"

    return DeliveryEstimate(
        id=f"deliv_{quote.id}_{logistics.id}",
        product_id=product_id,
        supplier_id=quote.supplier_id,
        logistics_quote_id=logistics.id,
        total_days_min=total_min,
        total_days_max=total_max,
        under_30_days_eligible=eligible,
        promise_text=promise_text,
        confirmation_status=status,
        missing_evidence=missing,
        evidence_checklist=checklist,
        provenance=ProvenanceMeta(
            epistemic_label=(
                EpistemicLabel.SIMULACION_DEMO
                if is_demo
                else EpistemicLabel.ESTIMACION_DEL_MODELO
            ),
            source_name="Delivery Promise Validator (AG-27 Gate <30d)",
            source_url_or_ref=f"{quote.id}->{logistics.id}",
            observed_at=ref_now,
            confidence=0.90 if eligible else 0.58,
            formula_or_method=(
                "total = lead_prod + prep + transito + aduana + ultima_milla; "
                "eligible <=> all_6_evidences == True AND total_max < 30"
            ),
            is_demo=is_demo,
        ),
    )
