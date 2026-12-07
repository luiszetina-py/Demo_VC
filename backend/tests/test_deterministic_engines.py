"""Gate 2: Deterministic Engines Unit & Integration Tests (Zero LLM arithmetic)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.db.seed_demo import build_demo_dataset
from app.engines.delivery_gate import evaluate_delivery_promise
from app.engines.forecasting import evaluate_challenger_vs_champion_and_baselines
from app.engines.optimizer import (
    compute_pareto_frontier,
    evaluate_buy_wait_negotiate,
    run_monte_carlo_landed_cost,
)
from app.engines.scoring import (
    compute_trend_momentum_score,
    format_literal_user_hypothesis_text,
)
from app.engines.tax_landed_cost import calculate_landed_cost, normalize_quote_to_fob_usd
from app.schemas.entities import Incoterm, PolicyAction


def test_incoterm_normalization_never_treats_exw_fob_cif_ddp_equal():
    demo = build_demo_dataset()
    q_fob = demo["quotes"][0]
    q_exw = demo["quotes"][1]
    q_cif = demo["quotes"][2]

    fob_norm, _ = normalize_quote_to_fob_usd(q_fob, 300)
    exw_norm, _ = normalize_quote_to_fob_usd(q_exw, 300)
    cif_norm, _ = normalize_quote_to_fob_usd(q_cif, 300)

    assert q_fob.incoterm == Incoterm.FOB
    assert fob_norm == 14.80
    assert q_exw.incoterm == Incoterm.EXW
    assert exw_norm > q_exw.unit_price_usd  # EXW adjusted upward for origin haulage/export
    assert q_cif.incoterm == Incoterm.CIF
    assert cif_norm < q_cif.unit_price_usd  # CIF stripped of ocean freight+insurance


def test_landed_cost_16_items_and_taxes_deterministic():
    demo = build_demo_dataset()
    lc = calculate_landed_cost(
        product=demo["product"],
        quote=demo["quotes"][0],
        logistics=demo["logistics_quotes"][0],
        quantity=300,
        fx_rate_usd_mxn=20.0,
        igi_rate_pct=15.0,
    )
    summed = (
        lc.merchandise_mxn
        + lc.samples_mxn
        + lc.inspection_mxn
        + lc.packaging_mxn
        + lc.international_freight_mxn
        + lc.insurance_mxn
        + lc.igi_tariff_mxn
        + lc.dta_mxn
        + lc.iva_mxn
        + lc.customs_broker_mxn
        + lc.warehousing_mxn
        + lc.last_mile_mxn
        + lc.platform_and_payment_fees_mxn
        + lc.fx_buffer_mxn
        + lc.contingency_mxn
    )
    assert abs(summed - lc.total_landed_cost_mxn) < 0.05
    assert abs((lc.total_landed_cost_mxn / 300.0) - lc.unit_landed_cost_mxn) < 0.05
    assert lc.igi_tariff_mxn > 0
    assert lc.dta_mxn >= 425.0
    assert lc.iva_mxn > 0


def test_strict_under_30_days_gate():
    demo = build_demo_dataset()
    now = datetime.now(timezone.utc)
    q_ok = demo["quotes"][0]
    log_air = demo["logistics_quotes"][0]
    log_sea = demo["logistics_quotes"][1]

    # Case 1: All 6 evidences verified and total_max < 30 -> eligible
    d_air = evaluate_delivery_promise(demo["product"].id, q_ok, log_air, now_utc=now)
    assert d_air.total_days_max < 30
    assert d_air.under_30_days_eligible is True
    assert d_air.confirmation_status == "confirmado_elegible_lt30d"
    assert "menor a 30 días" in d_air.promise_text.lower()

    # Case 2: Sea LCL >= 30 days -> blocked to 'por confirmar'
    d_sea = evaluate_delivery_promise(demo["product"].id, q_ok, log_sea, now_utc=now)
    assert d_sea.total_days_max >= 30
    assert d_sea.under_30_days_eligible is False
    assert d_sea.confirmation_status == "por confirmar"

    # Case 3: Even fast Air route, if inventory NOT confirmed -> blocked to 'por confirmar'
    q_unconfirmed = q_ok.model_copy(deep=True)
    q_unconfirmed.inventory_confirmed = False
    d_no_inv = evaluate_delivery_promise(demo["product"].id, q_unconfirmed, log_air, now_utc=now)
    assert d_no_inv.under_30_days_eligible is False
    assert d_no_inv.confirmation_status == "por confirmar"
    assert any("inventario" in m.lower() for m in d_no_inv.missing_evidence)

    # Case 4: Expired quote -> blocked
    q_exp = q_ok.model_copy(deep=True)
    q_exp.valid_until = now - timedelta(days=1)
    d_exp = evaluate_delivery_promise(demo["product"].id, q_exp, log_air, now_utc=now)
    assert d_exp.under_30_days_eligible is False
    assert d_exp.confirmation_status == "por confirmar"


def test_buy_wait_negotiate_policy_hard_blocks():
    demo = build_demo_dataset()
    prod = demo["product"]
    sup = demo["suppliers"][0]
    ver = demo["verifications"][sup.id]
    q = demo["quotes"][0]
    lc = demo["landed_cost_air"]
    deliv = demo["delivery_air"]

    # Clean case -> BUY NOW
    p_buy = evaluate_buy_wait_negotiate(prod, sup, ver, q, lc, deliv)
    assert p_buy.action == PolicyAction.BUY_NOW
    assert p_buy.hard_blocks_triggered == []

    # Beneficiary change without verification -> WAIT hard block
    ver_ben = ver.model_copy(deep=True)
    ver_ben.beneficiary_change_flagged = True
    p_ben = evaluate_buy_wait_negotiate(prod, sup, ver_ben, q, lc, deliv)
    assert p_ben.action == PolicyAction.WAIT
    assert len(p_ben.hard_blocks_triggered) >= 1

    # Incomplete KYC -> CHANGE SUPPLIER
    ver_kyc = ver.model_copy(deep=True)
    ver_kyc.kyc_status = "pendiente"
    p_kyc = evaluate_buy_wait_negotiate(prod, sup, ver_kyc, q, lc, deliv)
    assert p_kyc.action == PolicyAction.CHANGE_SUPPLIER

    # IP restricted -> DO NOT BUY
    prod_ip = prod.model_copy(deep=True)
    prod_ip.is_ip_restricted = True
    p_ip = evaluate_buy_wait_negotiate(prod_ip, sup, ver, q, lc, deliv)
    assert p_ip.action == PolicyAction.DO_NOT_BUY

    # Low margin -> NEGOTIATE
    lc_low = lc.model_copy(deep=True)
    lc_low.net_margin_pct = 12.0
    p_low = evaluate_buy_wait_negotiate(prod, sup, ver, q, lc_low, deliv)
    assert p_low.action == PolicyAction.NEGOTIATE


def test_scoring_comments_pareto_monte_carlo_and_6_baselines():
    demo = build_demo_dataset()
    ts = compute_trend_momentum_score(
        product_id="p_test",
        conversation_growth=80,
        comment_purchase_intent=80,
        creator_diversity=80,
        search_acceleration=80,
        marketplace_signals=80,
        temporal_persistence=80,
        sentiment_reviews=80,
        competitive_supply=80,
        mexico_market_fit=80,
        post_landed_margin_score=80,
        local_demand_score=80,
        supplier_reliability=80,
        logistics_viability=80,
        differentiation_score=80,
        evidence_freshness_score=80,
    )
    assert ts.trend_momentum_score == 80.0
    assert ts.product_opportunity_score == 80.0
    assert ts.is_calibrated_probability is False

    # Comment deduplication & 8 categories
    cs = demo["comment_summary"]
    assert cs["duplicates_removed"] == 1
    assert len(cs["category_counts"]) == 8

    # Literal hypothesis template
    lit = format_literal_user_hypothesis_text("Chaqueta Geo 2026", "señal MX", "$14.80 USD", "19–26 días")
    assert "no una garantía hasta confirmar inventario, pago y transporte." in lit

    # Pareto + Monte Carlo
    pareto = compute_pareto_frontier(
        demo["product"], demo["suppliers"], demo["verifications"], demo["quotes"], demo["logistics_quotes"]
    )
    assert any(p.is_pareto_optimal for p in pareto)
    mc = run_monte_carlo_landed_cost(demo["landed_cost_air"], demo["delivery_air"], trials=300)
    assert mc.p10_unit_landed_mxn <= mc.p50_unit_landed_mxn <= mc.p90_unit_landed_mxn

    # 6 baselines in governance evaluation
    ev_res = evaluate_challenger_vs_champion_and_baselines()
    assert len(ev_res["baselines"]) == 6
    assert ev_res["evaluation"].leakage_free_verified is True
