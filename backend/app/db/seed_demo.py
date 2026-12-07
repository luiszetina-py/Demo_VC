"""Demo Seed Repository — 'Chaqueta Geo 2026' (DEMO - DATOS SIMULADOS) + 32 MX States."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

from app.engines.delivery_gate import evaluate_delivery_promise
from app.engines.forecasting import build_conditioned_forecast
from app.engines.optimizer import (
    compute_pareto_frontier,
    evaluate_buy_wait_negotiate,
    run_monte_carlo_landed_cost,
)
from app.engines.scoring import (
    analyze_comments_taxonomy,
    compute_trend_momentum_score,
    format_literal_user_hypothesis_text,
)
from app.engines.tax_landed_cost import calculate_landed_cost, normalize_quote_to_fob_usd
from app.schemas.entities import (
    Approval,
    Comment,
    CommentCategory,
    CommentIntent,
    CommercialOffer,
    Creator,
    EpistemicLabel,
    Hypothesis,
    Incoterm,
    LogisticsQuote,
    Order,
    Payment,
    PriceTier,
    Product,
    ProductEntityMatch,
    ProductSample,
    ProductVariant,
    ProvenanceMeta,
    Shipment,
    SocialPost,
    StoreConnection,
    StoreProduct,
    Supplier,
    SupplierQuote,
    SupplierVerification,
    SupplierVerificationStatus,
    ThesisEvidence,
    TrendSignal,
    ConnectorStatus,
)
from app.security.prompt_defense import sanitize_external_text

DEMO_BANNER = "DEMO - DATOS SIMULADOS"

# All 32 Mexican Federal Entities
MEXICO_32_STATES: list[tuple[str, str, float, int, float]] = [
    ("CDMX", "Ciudad de México", 91.4, 1420, 48.2),
    ("NL", "Nuevo León", 86.2, 980, 44.6),
    ("JAL", "Jalisco", 83.5, 890, 41.8),
    ("QRO", "Querétaro", 78.9, 510, 39.2),
    ("MEX", "Estado de México", 77.4, 1120, 34.5),
    ("PUE", "Puebla", 72.1, 460, 31.4),
    ("GTO", "Guanajuato", 69.8, 395, 29.0),
    ("YUC", "Yucatán", 66.4, 310, 35.1),
    ("BC", "Baja California", 68.7, 360, 27.6),
    ("QROO", "Quintana Roo", 64.9, 290, 33.0),
    ("CHIH", "Chihuahua", 61.2, 240, 25.4),
    ("SON", "Sonora", 59.5, 225, 22.9),
    ("COAH", "Coahuila", 60.8, 250, 24.1),
    ("VER", "Veracruz", 58.3, 310, 20.8),
    ("AGS", "Aguascalientes", 62.0, 185, 26.7),
    ("SLP", "San Luis Potosí", 59.1, 210, 23.3),
    ("MICH", "Michoacán", 54.6, 205, 19.4),
    ("SIN", "Sinaloa", 56.2, 215, 21.5),
    ("TAM", "Tamaulipas", 53.9, 190, 18.7),
    ("MOR", "Morelos", 57.4, 165, 22.1),
    ("HGO", "Hidalgo", 52.8, 175, 18.9),
    ("OAX", "Oaxaca", 48.3, 140, 16.4),
    ("CHIS", "Chiapas", 45.7, 130, 15.2),
    ("TAB", "Tabasco", 47.9, 125, 16.8),
    ("DGO", "Durango", 49.4, 110, 17.5),
    ("ZAC", "Zacatecas", 46.5, 95, 14.8),
    ("NAY", "Nayarit", 50.1, 105, 18.1),
    ("BCS", "Baja California Sur", 55.0, 120, 24.9),
    ("COL", "Colima", 51.2, 92, 19.6),
    ("CAMP", "Campeche", 46.8, 84, 15.9),
    ("TLAX", "Tlaxcala", 47.1, 88, 16.2),
    ("GRO", "Guerrero", 44.2, 112, 13.7),
]


def _prov(source: str, formula: str = "", conf: float = 0.85, label: EpistemicLabel = EpistemicLabel.SIMULACION_DEMO) -> ProvenanceMeta:
    return ProvenanceMeta(
        epistemic_label=label,
        source_name=source,
        source_url_or_ref="demo://chaqueta-geo-2026",
        observed_at=datetime.now(timezone.utc),
        confidence=conf,
        formula_or_method=formula,
        is_demo=True,
        demo_banner=DEMO_BANNER,
    )


def build_demo_dataset() -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    prod_id = "prod_chaqueta_geo_2026"

    # 1. Product + 10-point validation
    product = Product(
        id=prod_id,
        sku_root="PMX-GEO-2026",
        name="Chaqueta Geo 2026",
        category="Outerwear Técnico / Techwear Urbano",
        hs_code_tentative="6201.40.99",
        description=(
            "Chaqueta técnica rompevientos impermeable 3-capas con corte geométrico articulado, "
            "costuras termoselladas y bolsillos modulares. Producto ancla de simulación Pay Mex."
        ),
        local_retail_price_mxn=1190.0,
        is_ip_restricted=False,
        regulatory_flags=["Requiere etiquetado textil NOM-004-SE-2021 previo a comercialización en México."],
        ten_point_validation={
            "1_entidad_resuelta": {"status": "pass", "detail": "SKU raíz PMX-GEO-2026 con 6 variantes tallas S/M/L y 2 colores."},
            "2_intencion_vs_vanidad": {"status": "pass", "detail": "38.5% comentarios de intención real separados de likes/vistas."},
            "3_diversidad_creadores": {"status": "pass", "detail": "3 creadores independientes en CDMX, NL y JAL (sin monopolio de un solo perfil)."},
            "4_persistencia_temporal": {"status": "pass", "detail": "Señal sostenida 4 semanas consecutivas vs baseline histórico (4.5x)."},
            "5_ajuste_mexico": {"status": "pass", "detail": "Temporada otoño-invierno/lluvias ligeras CDMX-MTY-GDL; rango precio $990–$1,290 MXN."},
            "6_kyc_proveedores": {"status": "pass_with_caveat", "detail": "2 proveedores con KYC verificado; 1 proveedor bloqueado por KYC pendiente."},
            "7_normalizacion_incoterms": {"status": "pass", "detail": "EXW, FOB y CIF normalizados determinísticamente a base FOB equivalente."},
            "8_landed_cost_completo": {"status": "pass", "detail": "16 rubros transparentes incluyendo IGI 15%, DTA 8‰, IVA 16% y última milla."},
            "9_compuerta_entrega_30d": {"status": "conditional", "detail": "Aéreo consolidado 19–26d elegible; Marítimo LCL 35–46d marcado 'por confirmar'."},
            "10_cumplimiento_ip_nom": {"status": "pass", "detail": "Diseño genérico libre de marcas registradas; requiere etiqueta NOM-004 en aduana/almacén."},
        },
        provenance=_prov("Catálogo Pay Mex + AG-15 Entity Resolution"),
    )

    variants = [
        ProductVariant(id="var_s_obs", product_id=prod_id, sku="PMX-GEO-26-OBS-S", size="S", color="Obsidian Navy", material_spec="Nylon Ripstop 3L DWR", weight_kg=0.58, volume_cbm=0.0038, demand_share_pct=18.0),
        ProductVariant(id="var_m_obs", product_id=prod_id, sku="PMX-GEO-26-OBS-M", size="M", color="Obsidian Navy", material_spec="Nylon Ripstop 3L DWR", weight_kg=0.62, volume_cbm=0.0041, demand_share_pct=31.0),
        ProductVariant(id="var_l_obs", product_id=prod_id, sku="PMX-GEO-26-OBS-L", size="L", color="Obsidian Navy", material_spec="Nylon Ripstop 3L DWR", weight_kg=0.66, volume_cbm=0.0044, demand_share_pct=21.0),
        ProductVariant(id="var_s_arc", product_id=prod_id, sku="PMX-GEO-26-ARC-S", size="S", color="Arctic Slate", material_spec="Nylon Ripstop 3L DWR", weight_kg=0.58, volume_cbm=0.0038, demand_share_pct=8.0),
        ProductVariant(id="var_m_arc", product_id=prod_id, sku="PMX-GEO-26-ARC-M", size="M", color="Arctic Slate", material_spec="Nylon Ripstop 3L DWR", weight_kg=0.62, volume_cbm=0.0041, demand_share_pct=14.0),
        ProductVariant(id="var_l_arc", product_id=prod_id, sku="PMX-GEO-26-ARC-L", size="L", color="Arctic Slate", material_spec="Nylon Ripstop 3L DWR", weight_kg=0.66, volume_cbm=0.0044, demand_share_pct=8.0),
    ]

    entity_matches = [
        ProductEntityMatch(
            id="em_1",
            product_id=prod_id,
            source_phrase="chamarra geométrica impermeable viral 2026",
            canonical_name="Chaqueta Geo 2026",
            match_confidence=0.94,
            matched_variants=["PMX-GEO-26-OBS-M", "PMX-GEO-26-OBS-L"],
            provenance=_prov("AG-15 Entity Resolution"),
        ),
        ProductEntityMatch(
            id="em_2",
            product_id=prod_id,
            source_phrase="rompevientos techwear cortes geo azul oscuro",
            canonical_name="Chaqueta Geo 2026",
            match_confidence=0.89,
            matched_variants=["PMX-GEO-26-OBS-S", "PMX-GEO-26-ARC-M"],
            provenance=_prov("AG-15 Entity Resolution"),
        ),
    ]

    # 2. All 32 Mexican States Geo-Demand Signals
    geo_signals: list[TrendSignal] = []
    for idx, (code, name, opp, mentions, growth) in enumerate(MEXICO_32_STATES):
        sig_type = (
            "compra_reportada"
            if idx < 4
            else ("intencion_inferida" if idx < 18 else "promocion_observada")
        )
        geo_signals.append(
            TrendSignal(
                id=f"sig_mx_{code.lower()}",
                product_id=prod_id,
                platform="TikTok / Instagram / Búsquedas (DEMO)",
                state_code=code,
                state_name=name,
                city={"CDMX": "CDMX Centro/Roma", "NL": "Monterrey", "JAL": "Guadalajara", "QRO": "Santiago de Querétaro"}.get(code),
                signal_type=sig_type,  # type: ignore[arg-type]
                mentions_count=mentions,
                growth_pct_7d=growth,
                hashtags=["#ChaquetaGeo2026", "#TechwearMX", "#OutfitsCDMX" if code == "CDMX" else "#ModaUrbanaMX"],
                sampling_coverage_pct=round(max(24.0, min(92.0, opp * 0.88)), 1),
                sampling_bias_note=(
                    "Sesgo urbano juvenil (18–34 años, redes visuales); muestra simulada agregada a nivel estatal sin rastreo individual."
                ),
                provenance=_prov("Geo-Demand Intelligence MX (AG-01/AG-08)"),
            )
        )

    # 3. Fictional Creators (>=2, never ranked by followers alone)
    creators = [
        Creator(
            id="cr_valeria_mx",
            handle="@valeria.urbanmx",
            display_name="Valeria Mendoza [Perfil Demo]",
            platform="TikTok",
            state_code="CDMX",
            state_name="Ciudad de México",
            followers=148000,
            engagement_rate=7.8,
            purchase_intent_comment_ratio=0.41,
            organic_vs_sponsored_ratio=0.88,
            creator_quality_score=89.4,
            authenticity_note="Alta proporción de preguntas sobre tallas, precio y envío en México; métricas simuladas sin inferencias personales no verificadas.",
            ranking_criteria={
                "intencion_compra_peso": 40.0,
                "calidad_comentarios_peso": 25.0,
                "contenido_organico_peso": 20.0,
                "consistencia_temporal_peso": 15.0,
            },
            provenance=_prov("AG-09/AG-10 Creator Discovery & Quality (DEMO)"),
        ),
        Creator(
            id="cr_mateo_nl",
            handle="@mateo.techwear",
            display_name="Mateo Garza [Perfil Demo]",
            platform="Instagram Reels",
            state_code="NL",
            state_name="Nuevo León",
            followers=92500,
            engagement_rate=9.2,
            purchase_intent_comment_ratio=0.44,
            organic_vs_sponsored_ratio=0.92,
            creator_quality_score=91.2,
            authenticity_note="Reseñas técnicas de impermeabilidad y gramaje; cero patrocinios declarados en los últimos 30 días (DEMO).",
            ranking_criteria={
                "intencion_compra_peso": 40.0,
                "calidad_comentarios_peso": 25.0,
                "contenido_organico_peso": 20.0,
                "consistencia_temporal_peso": 15.0,
            },
            provenance=_prov("AG-09/AG-10 Creator Discovery & Quality (DEMO)"),
        ),
        Creator(
            id="cr_camila_jal",
            handle="@camila.estilo_gdl",
            display_name="Camila Ríos [Perfil Demo]",
            platform="YouTube Shorts",
            state_code="JAL",
            state_name="Jalisco",
            followers=312000,
            engagement_rate=4.1,
            purchase_intent_comment_ratio=0.19,
            organic_vs_sponsored_ratio=0.52,
            creator_quality_score=71.8,
            authenticity_note="Mayor alcance en seguidores pero menor proporción de intención de compra y mayor carga de clips promocionales (DEMO).",
            ranking_criteria={
                "intencion_compra_peso": 40.0,
                "calidad_comentarios_peso": 25.0,
                "contenido_organico_peso": 20.0,
                "consistencia_temporal_peso": 15.0,
            },
            provenance=_prov("AG-09/AG-10 Creator Discovery & Quality (DEMO)"),
        ),
    ]

    posts = [
        SocialPost(
            id="post_1",
            creator_id="cr_valeria_mx",
            platform="TikTok",
            product_id=prod_id,
            state_code="CDMX",
            caption_sanitized="Probando la Chaqueta Geo 2026 bajo lluvia en Roma Norte — costuras selladas y corte limpio.",
            published_at=now - timedelta(days=5),
            views=284000,
            likes=21900,
            shares=1840,
            comments_count=612,
            engagement_rate=8.5,
            is_sponsored=False,
            sponsored_disclosure="Orgánico observado (sin etiqueta pagada)",
            provenance=_prov("AG-02 TikTok Trend Analyst (DEMO)"),
        ),
        SocialPost(
            id="post_2",
            creator_id="cr_mateo_nl",
            platform="Instagram Reels",
            product_id=prod_id,
            state_code="NL",
            caption_sanitized="Comparativa rompevientos técnico para clima cambiante en Monterrey: tela 3L vs genérica.",
            published_at=now - timedelta(days=3),
            views=162000,
            likes=14900,
            shares=1190,
            comments_count=418,
            engagement_rate=10.1,
            is_sponsored=False,
            sponsored_disclosure="Orgánico observado",
            provenance=_prov("AG-03 Instagram Trend Analyst (DEMO)"),
        ),
        SocialPost(
            id="post_3",
            creator_id="cr_camila_jal",
            platform="YouTube Shorts",
            product_id=prod_id,
            state_code="JAL",
            caption_sanitized="Outfits urbanos otoño Guadalajara con chaqueta geométrica oscura.",
            published_at=now - timedelta(days=9),
            views=410000,
            likes=16800,
            shares=790,
            comments_count=285,
            engagement_rate=4.3,
            is_sponsored=True,
            sponsored_disclosure="Colaboración comercial declarada",
            provenance=_prov("AG-05 YouTube & Video Commerce Analyst (DEMO)"),
        ),
    ]

    # 4. Comments across all 8 categories (+ duplicate for dedup verification)
    raw_comment_specs: list[tuple[str, str, str, CommentCategory, str, float | None, str | None, str]] = [
        ("c_01", "post_1", "CDMX", CommentCategory.INTENCION, "¿Dónde la compro en CDMX? Quiero talla M en Obsidian Navy hoy.", 1200.0, "M / Obsidian Navy", "2026-W49"),
        ("c_02", "post_1", "CDMX", CommentCategory.INTENCION, "Info para pedir dos piezas con envío a Querétaro porfa.", 1150.0, "2 piezas", "2026-W49"),
        ("c_03", "post_2", "NL", CommentCategory.PRECIO, "Se ve increíble, pero ¿cuánto cuesta? Si anda en $1,190 MXN sí la armo.", 1190.0, None, "2026-W49"),
        ("c_04", "post_2", "NL", CommentCategory.DISPONIBILIDAD, "¿Tienen talla M y L en stock o tarda más de un mes en llegar a Monterrey?", None, "M, L", "2026-W49"),
        ("c_05", "post_1", "CDMX", CommentCategory.CALIDAD, "¿Sí aguanta lluvia fuerte o solo brisa? ¿Qué tal los cierres y costuras?", None, "Impermeabilidad", "2026-W48"),
        ("c_06", "post_3", "JAL", CommentCategory.ALTERNATIVAS, "En tienda departamental una similar cuesta $2,800, ¿hay versión más barata?", 2800.0, None, "2026-W48"),
        ("c_07", "post_2", "NL", CommentCategory.RECOMENDACION, "La compré hace dos semanas y el corte viene amplio, pidan su talla normal.", None, "Fit", "2026-W49"),
        ("c_08", "post_3", "JAL", CommentCategory.INSATISFACCION, "Compré una parecida en otro lado y tardó 48 días en aduana y llegó arrugada.", None, None, "2026-W48"),
        ("c_09", "post_1", "CDMX", CommentCategory.SPAM, "Visita mi perfil para ganar seguidores gratis ya!!!", None, None, "2026-W48"),
        ("c_10", "post_2", "NL", CommentCategory.INTENCION, "Pásame link de compra para pedir la Arctic Slate talla S!", 1100.0, "S / Arctic Slate", "2026-W49"),
        ("c_11", "post_1", "MEX", CommentCategory.PRECIO, "Si baja de $1,250 pesos con envío incluido a Naucalpan me apunto.", 1250.0, None, "2026-W49"),
        ("c_12", "post_2", "QRO", CommentCategory.DISPONIBILIDAD, "¿Hay entrega antes de fin de mes o es sobre pedido desde Asia?", None, None, "2026-W49"),
        ("c_13", "post_1", "CDMX", CommentCategory.CALIDAD, "El acabado ripstop se nota resistente para bici urbana.", None, None, "2026-W48"),
        ("c_14", "post_3", "JAL", CommentCategory.INTENCION, "Me interesa comprar lote de 20 piezas para mi boutique en GDL.", 950.0, "Mayoreo", "2026-W49"),
        # Exact duplicate to test deduplication
        ("c_15_dup", "post_1", "CDMX", CommentCategory.INTENCION, "¿Dónde la compro en CDMX? Quiero talla M en Obsidian Navy hoy.", 1200.0, "M / Obsidian Navy", "2026-W49"),
    ]

    comments: list[Comment] = []
    comment_intents: list[CommentIntent] = []
    seen_hashes: set[str] = set()
    for cid, pid, st, cat, raw_txt, price_mxn, var_cue, week in raw_comment_specs:
        san = sanitize_external_text(raw_txt, source=f"comment:{cid}")
        h = hashlib.sha256(san.sanitized_text.lower().encode("utf-8")).hexdigest()[:16]
        is_dup = h in seen_hashes
        seen_hashes.add(h)
        comments.append(
            Comment(
                id=cid,
                post_id=pid,
                product_id=prod_id,
                state_code=st,
                text_sanitized=san.sanitized_text,
                created_at=now - timedelta(days=2),
                dedup_hash=h,
                is_duplicate=is_dup,
                week_bucket=week,
                provenance=_prov("AG-11 Comment Mining (Sanitizado)"),
            )
        )
        comment_intents.append(
            CommentIntent(
                id=f"ci_{cid}",
                comment_id=cid,
                product_id=prod_id,
                category=cat,
                confidence=0.91,
                extracted_price_mention_mxn=price_mxn,
                extracted_variant_cue=var_cue,
                rationale=f"Clasificado en categoría '{cat.value}' por AG-12 Purchase Intent Classifier.",
                provenance=_prov("AG-12/AG-13 Comment Classification"),
            )
        )

    comment_summary = analyze_comments_taxonomy(comments, comment_intents)

    # 5. Fictional Asian Suppliers + KYC + Quotes + Samples + Logistics
    suppliers = [
        Supplier(
            id="sup_vertex_shenzhen_demo",
            name="Shenzhen Vertex Apparel Tech Co. [Proveedor Demo]",
            country="China",
            city="Shenzhen, Guangdong",
            is_fictional_demo=True,
            years_operating=8,
            main_capabilities=["Outerwear técnico 3-capas", "Costura termosellada", "Etiquetado NOM-004 en origen"],
            defect_rate_reported_pct=1.4,
            on_time_rate_pct=94.5,
            ip_compliance_clear=True,
            lifecycle_states=[
                SupplierVerificationStatus.PROVEEDOR_IDENTIFICADO,
                SupplierVerificationStatus.VERIFICACION_COMPLETA,
                SupplierVerificationStatus.COTIZACION_CONFIRMADA,
                SupplierVerificationStatus.MUESTRA_VALIDADA,
                SupplierVerificationStatus.COSTO_CONFIRMADO,
                SupplierVerificationStatus.LOGISTICA_COTIZADA,
            ],
            provenance=_prov("AG-21/AG-22 Asia Sourcing & KYC (DEMO)"),
        ),
        Supplier(
            id="sup_ningbo_pacific_demo",
            name="Ningbo Pacific Outerwear Mfg. [Proveedor Demo]",
            country="China",
            city="Ningbo, Zhejiang",
            is_fictional_demo=True,
            years_operating=6,
            main_capabilities=["Rompevientos ripstop", "Producción alto volumen", "Empaque exportación"],
            defect_rate_reported_pct=2.3,
            on_time_rate_pct=88.0,
            ip_compliance_clear=True,
            lifecycle_states=[
                SupplierVerificationStatus.PROVEEDOR_IDENTIFICADO,
                SupplierVerificationStatus.VERIFICACION_COMPLETA,
                SupplierVerificationStatus.COTIZACION_CONFIRMADA,
                SupplierVerificationStatus.MUESTRA_SOLICITADA,
                SupplierVerificationStatus.COSTO_ESTIMADO,
                SupplierVerificationStatus.LOGISTICA_ESTIMADA,
            ],
            provenance=_prov("AG-21/AG-22 Asia Sourcing & KYC (DEMO)"),
        ),
        Supplier(
            id="sup_hk_pearl_pending_demo",
            name="HK Pearl Garment Trading [Proveedor Demo — KYC Pendiente]",
            country="Hong Kong",
            city="Kowloon, Hong Kong",
            is_fictional_demo=True,
            years_operating=3,
            main_capabilities=["Trading textil multimarca", "Consolidación rápida"],
            defect_rate_reported_pct=3.9,
            on_time_rate_pct=79.0,
            ip_compliance_clear=True,
            lifecycle_states=[
                SupplierVerificationStatus.PROVEEDOR_IDENTIFICADO,
                SupplierVerificationStatus.VERIFICACION_PENDIENTE,
                SupplierVerificationStatus.COTIZACION_PENDIENTE,
                SupplierVerificationStatus.MUESTRA_NO_SOLICITADA,
                SupplierVerificationStatus.COSTO_ESTIMADO,
                SupplierVerificationStatus.LOGISTICA_ESTIMADA,
            ],
            provenance=_prov("AG-21/AG-22 Asia Sourcing & KYC (DEMO)"),
        ),
    ]

    verifications = {
        "sup_vertex_shenzhen_demo": SupplierVerification(
            id="kyc_vertex",
            supplier_id="sup_vertex_shenzhen_demo",
            kyc_status="verificado",
            beneficiary_account_verified=True,
            beneficiary_change_flagged=False,
            business_license_checked=True,
            factory_audit_available=True,
            missing_docs=[],
            verified_at=now - timedelta(days=4),
            provenance=_prov("AG-22 Supplier KYC"),
        ),
        "sup_ningbo_pacific_demo": SupplierVerification(
            id="kyc_ningbo",
            supplier_id="sup_ningbo_pacific_demo",
            kyc_status="verificado",
            beneficiary_account_verified=True,
            beneficiary_change_flagged=False,
            business_license_checked=True,
            factory_audit_available=False,
            missing_docs=["Reporte BSCI actualizado"],
            verified_at=now - timedelta(days=10),
            provenance=_prov("AG-22 Supplier KYC"),
        ),
        "sup_hk_pearl_pending_demo": SupplierVerification(
            id="kyc_hk_pearl",
            supplier_id="sup_hk_pearl_pending_demo",
            kyc_status="pendiente",
            beneficiary_account_verified=False,
            beneficiary_change_flagged=True,
            business_license_checked=False,
            factory_audit_available=False,
            missing_docs=["Licencia comercial HK vigente", "Verificación cuenta beneficiaria", "Auditoría de planta"],
            verified_at=None,
            provenance=_prov("AG-22 Supplier KYC"),
        ),
    }

    quotes_raw = [
        {
            "id": "quote_vertex_fob_300",
            "supplier_id": "sup_vertex_shenzhen_demo",
            "incoterm": Incoterm.FOB,
            "moq": 150,
            "unit_price_usd": 14.80,
            "tiers": [
                PriceTier(min_qty=150, max_qty=299, unit_price_usd=15.60),
                PriceTier(min_qty=300, max_qty=599, unit_price_usd=14.80),
                PriceTier(min_qty=600, max_qty=None, unit_price_usd=13.75),
            ],
            "prod_min": 5,
            "prod_max": 7,
            "status": SupplierVerificationStatus.COTIZACION_CONFIRMADA,
            "inv_ok": True,
            "cap_ok": True,
        },
        {
            "id": "quote_ningbo_exw_300",
            "supplier_id": "sup_ningbo_pacific_demo",
            "incoterm": Incoterm.EXW,
            "moq": 200,
            "unit_price_usd": 13.40,
            "tiers": [
                PriceTier(min_qty=200, max_qty=499, unit_price_usd=13.40),
                PriceTier(min_qty=500, max_qty=None, unit_price_usd=12.50),
            ],
            "prod_min": 9,
            "prod_max": 12,
            "status": SupplierVerificationStatus.COTIZACION_CONFIRMADA,
            "inv_ok": True,
            "cap_ok": True,
        },
        {
            "id": "quote_hk_cif_150",
            "supplier_id": "sup_hk_pearl_pending_demo",
            "incoterm": Incoterm.CIF,
            "moq": 100,
            "unit_price_usd": 15.90,
            "tiers": [
                PriceTier(min_qty=100, max_qty=None, unit_price_usd=15.90),
            ],
            "prod_min": 8,
            "prod_max": 14,
            "status": SupplierVerificationStatus.COTIZACION_PENDIENTE,
            "inv_ok": False,
            "cap_ok": False,
        },
    ]

    quotes: list[SupplierQuote] = []
    for qd in quotes_raw:
        q_obj = SupplierQuote(
            id=qd["id"],
            supplier_id=qd["supplier_id"],
            product_id=prod_id,
            variant_spec="Chaqueta Geo 2026 · Ripstop 3L · Tallas S/M/L · NOM-004 ready",
            incoterm=qd["incoterm"],
            currency="USD",
            moq=qd["moq"],
            unit_price_usd=qd["unit_price_usd"],
            price_tiers=qd["tiers"],
            production_lead_days_min=qd["prod_min"],
            production_lead_days_max=qd["prod_max"],
            quote_status=qd["status"],
            valid_until=now + timedelta(days=14),
            inventory_confirmed=qd["inv_ok"],
            capacity_confirmed=qd["cap_ok"],
            normalized_fob_equivalent_usd=1.0,
            normalization_notes="pending",
            provenance=_prov("AG-23 Price & MOQ Analyst (DEMO)"),
        )
        fob_eq, norm_note = normalize_quote_to_fob_usd(q_obj, 300)
        q_obj.normalized_fob_equivalent_usd = fob_eq
        q_obj.normalization_notes = norm_note
        quotes.append(q_obj)

    samples = [
        ProductSample(
            id="smp_vertex",
            supplier_id="sup_vertex_shenzhen_demo",
            product_id=prod_id,
            status="validada",
            sample_cost_usd=65.0,
            inspection_score=93.5,
            notes="Prueba hidrostática >8,000mm aprobada; costuras termoselladas verificadas (DEMO).",
            provenance=_prov("AG-24 Product Quality & Spec (DEMO)"),
        ),
        ProductSample(
            id="smp_ningbo",
            supplier_id="sup_ningbo_pacific_demo",
            product_id=prod_id,
            status="solicitada",
            sample_cost_usd=58.0,
            inspection_score=None,
            notes="Muestra en tránsito hacia laboratorio de inspección textil.",
            provenance=_prov("AG-24 Product Quality & Spec (DEMO)"),
        ),
        ProductSample(
            id="smp_hk_pearl",
            supplier_id="sup_hk_pearl_pending_demo",
            product_id=prod_id,
            status="no_solicitada",
            sample_cost_usd=0.0,
            inspection_score=None,
            notes="Bloqueada hasta completar KYC de proveedor.",
            provenance=_prov("AG-24 Product Quality & Spec (DEMO)"),
        ),
    ]

    logistics_quotes = [
        # Scenario A: Validated <30d Air Consolidated (19-26 days)
        LogisticsQuote(
            id="log_vertex_air_consol",
            supplier_id="sup_vertex_shenzhen_demo",
            origin_port="Shenzhen (SZX/HKG)",
            destination_hub="AICM / AIFA CDMX Hub",
            mode="aereo_consol",
            quote_valid_until=now + timedelta(days=10),
            is_confirmed_quote=True,
            freight_usd=1620.0,
            insurance_usd=54.0,
            prep_days=2,
            transit_days_min=6,
            transit_days_max=9,
            customs_days_min=4,
            customs_days_max=5,
            last_mile_days_min=2,
            last_mile_days_max=3,
            route_viable=True,
            provenance=_prov("AG-26 Logistics Route Optimizer (DEMO)"),
        ),
        # Scenario B: Sea LCL (35-46 days -> triggers strict <30d gate block!)
        LogisticsQuote(
            id="log_vertex_sea_lcl",
            supplier_id="sup_vertex_shenzhen_demo",
            origin_port="Yantian, Shenzhen",
            destination_hub="Puerto Manzanillo -> CDMX",
            mode="maritimo_lcl",
            quote_valid_until=now + timedelta(days=12),
            is_confirmed_quote=True,
            freight_usd=640.0,
            insurance_usd=42.0,
            prep_days=3,
            transit_days_min=19,
            transit_days_max=25,
            customs_days_min=5,
            customs_days_max=7,
            last_mile_days_min=3,
            last_mile_days_max=4,
            route_viable=True,
            provenance=_prov("AG-26 Logistics Route Optimizer (DEMO)"),
        ),
        # Ningbo EXW Air/Sea (also >30d or unconfirmed logistics quote)
        LogisticsQuote(
            id="log_ningbo_sea_lcl",
            supplier_id="sup_ningbo_pacific_demo",
            origin_port="Ningbo Port",
            destination_hub="Manzanillo -> CDMX",
            mode="maritimo_lcl",
            quote_valid_until=now + timedelta(days=7),
            is_confirmed_quote=False,  # Deliberately unconfirmed to show <30d gate + policy block!
            freight_usd=590.0,
            insurance_usd=40.0,
            prep_days=3,
            transit_days_min=20,
            transit_days_max=26,
            customs_days_min=5,
            customs_days_max=8,
            last_mile_days_min=3,
            last_mile_days_max=4,
            route_viable=True,
            provenance=_prov("AG-26 Logistics Route Optimizer (DEMO)"),
        ),
        LogisticsQuote(
            id="log_hk_air_express",
            supplier_id="sup_hk_pearl_pending_demo",
            origin_port="Hong Kong (HKG)",
            destination_hub="CDMX",
            mode="aereo_express",
            quote_valid_until=now + timedelta(days=5),
            is_confirmed_quote=False,
            freight_usd=1980.0,
            insurance_usd=60.0,
            prep_days=3,
            transit_days_min=4,
            transit_days_max=6,
            customs_days_min=4,
            customs_days_max=7,
            last_mile_days_min=2,
            last_mile_days_max=3,
            route_viable=True,
            provenance=_prov("AG-26 Logistics Route Optimizer (DEMO)"),
        ),
    ]

    # Compute primary deterministic estimates for Chaqueta Geo 2026
    primary_quote = quotes[0]
    primary_log_air = logistics_quotes[0]
    primary_log_sea = logistics_quotes[1]

    landed_air = calculate_landed_cost(product, primary_quote, primary_log_air, 300)
    landed_sea = calculate_landed_cost(product, primary_quote, primary_log_sea, 300)
    delivery_air = evaluate_delivery_promise(prod_id, primary_quote, primary_log_air, now_utc=now)
    delivery_sea = evaluate_delivery_promise(prod_id, primary_quote, primary_log_sea, now_utc=now)

    # Compute deterministic scores
    trend_score = compute_trend_momentum_score(
        product_id=prod_id,
        conversation_growth=84.0,
        comment_purchase_intent=79.5,
        creator_diversity=81.0,
        search_acceleration=76.0,
        marketplace_signals=71.0,
        temporal_persistence=82.0,
        sentiment_reviews=85.0,
        competitive_supply=88.0,
        mexico_market_fit=87.0,
        post_landed_margin_score=min(100.0, max(0.0, landed_air.net_margin_pct * 2.1)),
        local_demand_score=86.0,
        supplier_reliability=91.0,
        logistics_viability=84.0,
        differentiation_score=74.0,
        evidence_freshness_score=89.0,
        baseline_mentions_avg=315.0,
        observed_mentions=1420.0,
        penalties=[("Concentración inicial en 3 zonas metropolitanas", 1.5)],
        contradictions=[
            "Creador @camila.estilo_gdl muestra alto volumen de vistas (410k) con baja intención de compra (19%) y contenido patrocinado; ponderado a la baja frente a creadores orgánicos.",
            "Ruta marítima LCL reduce costo unitario pero excede ventana de 30 días (38–48 días, marcado 'por confirmar').",
        ],
        insufficient_flags=["Sin telemetría POS/ventas propias verificadas aún (solo datos DEMO simulados)."],
    )

    forecast = build_conditioned_forecast(
        product_id=prod_id,
        momentum_score=trend_score.trend_momentum_score,
        intent_comments_count=comment_summary["category_counts"]["intencion"],
    )

    user_text = format_literal_user_hypothesis_text(
        product_name="Chaqueta Geo 2026",
        reasons="crecimiento sostenido de menciones en CDMX, Nuevo León y Jalisco (+48% 7d), 38.5% de comentarios con intención directa de compra por talla/precio y validación de muestra técnica 3-capas",
        verified_price_text="$13.75–$14.80 USD FOB Shenzhen (MOQ 150–600 u, DEMO)",
        estimated_date_range=f"{delivery_air.total_days_min}–{delivery_air.total_days_max} días (Aéreo consolidado confirmado) / {delivery_sea.total_days_min}–{delivery_sea.total_days_max} días 'por confirmar' (Marítimo LCL)",
    )

    hypothesis = Hypothesis(
        id="hyp_chaqueta_geo_2026",
        product_id=prod_id,
        statement=(
            "La Chaqueta Geo 2026 presenta demanda emergente verificable en corredores urbanos de México "
            "con margen neto positivo tras Landed Cost completo y viabilidad operativa controlada por compuerta <30 días."
        ),
        arguments_pro=[
            f"Trend Momentum Score de {trend_score.trend_momentum_score}/100 (4.5x sobre baseline histórico, no calibrado).",
            "38.5% de comentarios únicos deduplicados preguntan explícitamente por precio, tallas o link de compra.",
            f"Margen neto estimado de {landed_air.net_margin_pct:.1f}% (${landed_air.net_margin_mxn:.2f} MXN/u) en aéreo consolidado y {landed_sea.net_margin_pct:.1f}% en marítimo LCL.",
            "Proveedor Shenzhen Vertex [Demo] cuenta con KYC completo, muestra validada (93.5/100) e inventario listo.",
        ],
        arguments_contra=[
            "Sin historial de ventas verificadas en tienda propia (toda la evidencia actual es DEMO - DATOS SIMULADOS).",
            "Sensibilidad a tipo de cambio USD/MXN y arancel IGI 15% + IVA 16%.",
            "Ruta marítima económica supera el umbral de 30 días (38–48 días, bloqueada para promesa rápida).",
            "Requiere etiquetado NOM-004-SE-2021 previo a despacho comercial en México.",
        ],
        validation_criteria=[
            "Mantener >25% de intención de compra en comentarios orgánicos durante 14 días.",
            "Confirmar muestra piloto y costo final con margen neto >= 18% bajo FX <= 21.00 MXN/USD.",
            "Obtener aprobación humana (HITL) sobre orden de compra y ficha de tienda.",
        ],
        invalidation_criteria=[
            "Caída de margen neto debajo de 15% por alza en flete o tipo de cambio.",
            "Incremento de comentarios de insatisfacción por calidad > 12% semanal.",
            "Falta de cumplimiento de etiquetado NOM-004 o fallo en KYC/cuenta beneficiaria.",
        ],
        conclusion=(
            "Señal alcista condicionada: ejecutar lote piloto controlado (300 u) solo tras aprobación HITL y "
            "manteniendo transparente la diferencia entre entrega aérea (<30d elegible) y marítima ('por confirmar')."
        ),
        user_facing_summary=user_text,
        provenance=_prov("AG-19 Hypothesis & Thesis Generator"),
    )

    thesis_evidence = [
        ThesisEvidence(
            id="ev_1",
            hypothesis_id=hypothesis.id,
            product_id=prod_id,
            claim="Demanda emergente concentrada en CDMX (1,420 menciones), NL (980) y JAL (890).",
            supporting_ids=["sig_mx_cdmx", "sig_mx_nl", "sig_mx_jal"],
            contradicting_ids=[],
            freshness_hours=2.5,
            provenance=_prov("AG-31 Evidence Sentinel"),
        ),
        ThesisEvidence(
            id="ev_2",
            hypothesis_id=hypothesis.id,
            product_id=prod_id,
            claim="Separación entre alcance de vanidad (410k vistas patrocinadas) e intención real en comentarios (44% en creador técnico).",
            supporting_ids=["cr_valeria_mx", "cr_mateo_nl"],
            contradicting_ids=["cr_camila_jal"],
            freshness_hours=3.0,
            provenance=_prov("AG-10 / AG-12"),
        ),
    ]

    pareto_points = compute_pareto_frontier(
        product=product,
        suppliers=suppliers,
        verifications=verifications,
        quotes=quotes,
        logistics_quotes=logistics_quotes,
    )
    mc_air = run_monte_carlo_landed_cost(landed_air, delivery_air)
    policy_air = evaluate_buy_wait_negotiate(
        product=product,
        supplier=suppliers[0],
        verification=verifications[suppliers[0].id],
        quote=primary_quote,
        landed=landed_air,
        delivery=delivery_air,
        mc_summary=mc_air,
    )
    policy_sea = evaluate_buy_wait_negotiate(
        product=product,
        supplier=suppliers[0],
        verification=verifications[suppliers[0].id],
        quote=primary_quote,
        landed=landed_sea,
        delivery=delivery_sea,
    )
    # Blocked KYC supplier policy example
    landed_hk_blocked = calculate_landed_cost(product, quotes[2], logistics_quotes[3], 150)
    delivery_hk_blocked = evaluate_delivery_promise(prod_id, quotes[2], logistics_quotes[3], now_utc=now)
    policy_hk_blocked = evaluate_buy_wait_negotiate(
        product=product,
        supplier=suppliers[2],
        verification=verifications[suppliers[2].id],
        quote=quotes[2],
        landed=landed_hk_blocked,
        delivery=delivery_hk_blocked,
    )

    # 6. Pre-seeded Demo Store Connections, Offers, Orders, Payments, Shipments, Approvals
    stores = [
        StoreConnection(
            id="store_shopify_mx_demo",
            platform="shopify",
            store_name="UrbanTech MX Store [DEMO]",
            store_domain="urbantech-mx-demo.myshopify.com",
            connector_status=ConnectorStatus.DEMO,
            oauth_scopes=["read_products", "write_draft_products"],
            synced_products_count=1,
            is_demo=True,
            provenance=_prov("AG-28 Store Integration Agent (DEMO)"),
        ),
        StoreConnection(
            id="store_woo_gdl_demo",
            platform="woocommerce",
            store_name="Norte Outdoor Shop [DEMO]",
            store_domain="norteoutdoor-demo.mx",
            connector_status=ConnectorStatus.DEMO,
            oauth_scopes=["wc_rest_v3_read", "wc_rest_v3_draft"],
            synced_products_count=0,
            is_demo=True,
            provenance=_prov("AG-28 Store Integration Agent (DEMO)"),
        ),
        StoreConnection(
            id="store_magento_pending",
            platform="magento_adobe_commerce",
            store_name="B2B Corporativo MX [Por Conectar]",
            store_domain="b2b-corp.example.mx",
            connector_status=ConnectorStatus.REQUIERE_INTEGRACION,
            oauth_scopes=[],
            synced_products_count=0,
            is_demo=True,
            provenance=_prov("AG-28 Store Integration Agent"),
        ),
    ]

    store_products = [
        StoreProduct(
            id="sp_geo_shopify_draft",
            store_id="store_shopify_mx_demo",
            product_id=prod_id,
            draft_title="Chaqueta Geo 2026 Impermeable 3L (Edición Urbana MX)",
            draft_description_sanitized="Borrador generado por AG-29 Catalog Agent. Sujeto a aprobación humana antes de publicar en tienda.",
            suggested_price_mxn=1190.0,
            status="pendiente_aprobacion_humana",
            requires_human_approval=True,
            approval_id="apr_demo_store_pub",
            provenance=_prov("AG-29 Catalog & Listing Agent (DEMO)"),
        )
    ]

    offers = [
        CommercialOffer(
            id="off_geo_merchant_300",
            product_id=prod_id,
            target_audience="comerciante",
            quantity=300,
            unit_price_mxn=1190.0,
            total_price_mxn=357000.0,
            delivery_estimate=delivery_air,
            policy_action=policy_air.action,
            status="esperando_aprobacion_hitl",
            requires_human_approval=True,
            disclaimer="DEMO - DATOS SIMULADOS · Sin promesa de venta garantizada. Pago regulado vía SPEI/tarjeta habilitado solo tras aprobación humana.",
            provenance=_prov("AG-30 Commercial Offer & Checkout"),
        ),
        CommercialOffer(
            id="off_geo_consumer_1",
            product_id=prod_id,
            target_audience="consumidor",
            quantity=1,
            unit_price_mxn=1190.0,
            total_price_mxn=1190.0,
            delivery_estimate=delivery_sea,
            policy_action=policy_sea.action,
            status="borrador",
            requires_human_approval=True,
            disclaimer="DEMO - DATOS SIMULADOS · Entrega ruta marítima: 'por confirmar' (bloqueada promesa <30d).",
            provenance=_prov("AG-30 Commercial Offer & Checkout"),
        ),
    ]

    sample_order = Order(
        id="ord_demo_geo_001",
        offer_id="off_geo_merchant_300",
        product_id=prod_id,
        buyer_type="comerciante",
        quantity=300,
        total_mxn=357000.0,
        payment_method="spei_mxn",
        status="pendiente_hitl",
        provenance=_prov("AG-30 Order Staging (DEMO)"),
    )
    sample_payment = Payment(
        id="pay_demo_geo_001",
        order_id=sample_order.id,
        rail="spei_mxn",
        uses_crypto=False,
        amount_mxn=landed_air.total_landed_cost_mxn,
        status="pendiente_aprobacion_humana",
        approval_id="apr_demo_purchase_300",
        provenance=_prov("Módulo de Pagos Regulado Desacoplado (DEMO)"),
    )
    sample_shipment = Shipment(
        id="shp_demo_geo_001",
        order_id=sample_order.id,
        logistics_quote_id=primary_log_air.id,
        current_stage="aprobacion",
        milestones=[
            {"stage": "cotizacion", "label": "Cotización proveedor & flete", "status": "completed", "note": "FOB $14.80 + Aéreo $1,620 USD"},
            {"stage": "aprobacion", "label": "Aprobación Humana (HITL)", "status": "active", "note": "Pendiente autorización de compra"},
            {"stage": "pago", "label": "Pago regulado SPEI / Transferencia", "status": "pending", "note": "Habilitado solo post-HITL (0 cripto)"},
            {"stage": "preparacion", "label": "Preparación & Etiquetado NOM-004", "status": "pending", "note": "2 días en Shenzhen"},
            {"stage": "salida", "label": "Salida origen (SZX/HKG)", "status": "pending", "note": "Vuelo consolidado"},
            {"stage": "transporte", "label": "Transporte internacional", "status": "pending", "note": "6–9 días"},
            {"stage": "aduana", "label": "Despacho aduanero México", "status": "pending", "note": "IGI 15% + DTA + IVA 16%"},
            {"stage": "ultima_milla", "label": "Última milla nacional", "status": "pending", "note": "2–3 días CDMX/MTY/GDL"},
            {"stage": "entrega", "label": "Entrega en destino", "status": "pending", "note": "Total estimado 19–26 días"},
        ],
        tracking_status=ConnectorStatus.DEMO,
        provenance=_prov("AG-26/AG-27 Shipment Timeline (DEMO)"),
    )

    seed_approvals = [
        Approval(
            id="apr_demo_purchase_300",
            action_type="authorize_purchase",
            entity_ref="off_geo_merchant_300",
            title="Autorizar Lote Piloto · Chaqueta Geo 2026 (300 u · Aéreo Consolidado)",
            summary=f"Costo total Landed MXN: ${landed_air.total_landed_cost_mxn:,.2f} · Margen neto estimado: {landed_air.net_margin_pct:.1f}% · Plazo 19–26d (<30d elegible).",
            risk_level="medio",
            status="pending",
            requested_by_agent="AG-00 / AG-30",
            created_at=now - timedelta(minutes=18),
        ),
        Approval(
            id="apr_demo_store_pub",
            action_type="publish_store_product",
            entity_ref="sp_geo_shopify_draft",
            title="Publicar borrador en UrbanTech MX Store [DEMO Shopify]",
            summary="Ficha de producto con disclaimer 'DEMO - DATOS SIMULADOS', rango de entrega verificado y precio sugerido $1,190 MXN.",
            risk_level="bajo",
            status="pending",
            requested_by_agent="AG-28 / AG-29",
            created_at=now - timedelta(minutes=10),
        ),
        Approval(
            id="apr_demo_challenger_promo",
            action_type="promote_challenger_model",
            entity_ref="model_challenger_marl_v2_4",
            title="Promover Challenger MARL-JIT v2.4 (tras Shadow & Canary 5%)",
            summary="Superó Champion v2.1 y 6 baselines en holdout temporal sin fuga de datos (Transaction Efficiency 86.2 vs 81.4).",
            risk_level="alto",
            status="pending",
            requested_by_agent="AG-32",
            created_at=now - timedelta(minutes=5),
        ),
    ]

    # 8 Separate Revenue Lines (no crypto, never counting GMV as revenue)
    business_model_revenue_lines = [
        {"id": "rev_1", "name": "Fee de Coordinación / Gestión de Compra Asistida", "basis": "Porcentaje sobre servicio de gestión (no GMV)", "status": "MODELO"},
        {"id": "rev_2", "name": "Margen Comercial Directo en Lotes Seleccionados", "basis": "Diferencial neto post-landed cost", "status": "MODELO"},
        {"id": "rev_3", "name": "Suscripción SaaS Pay Mex FDE Studio (Comerciantes)", "basis": "Mensualidad por volumen de SKUs y conectores", "status": "MODELO"},
        {"id": "rev_4", "name": "Servicios de Verificación KYC & Inspección en Origen", "basis": "Tarifa fija por auditoría/muestra", "status": "MODELO"},
        {"id": "rev_5", "name": "Coordinación Logística & Despacho Aduanal Integrado", "basis": "Markup transparente sobre tarifa logística", "status": "MODELO"},
        {"id": "rev_6", "name": "Inteligencia Geo-Demanda & Alertas Tempranas API", "basis": "Licencia analítica B2B", "status": "MODELO"},
        {"id": "rev_7", "name": "Integración & Sincronización Multitienda (Shopify/Magento/Woo)", "basis": "Plan empresarial", "status": "MODELO"},
        {"id": "rev_8", "name": "Publicidad / Colocación Transparente Verificada (Sin sesgar ranking)", "basis": "Fee fijo etiquetado como patrocinado", "status": "MODELO"},
    ]

    return {
        "demo_banner": DEMO_BANNER,
        "product": product,
        "variants": variants,
        "entity_matches": entity_matches,
        "geo_signals": geo_signals,
        "creators": creators,
        "posts": posts,
        "comments": comments,
        "comment_intents": comment_intents,
        "comment_summary": comment_summary,
        "suppliers": suppliers,
        "verifications": verifications,
        "quotes": quotes,
        "samples": samples,
        "logistics_quotes": logistics_quotes,
        "landed_cost_air": landed_air,
        "landed_cost_sea": landed_sea,
        "delivery_air": delivery_air,
        "delivery_sea": delivery_sea,
        "trend_score": trend_score,
        "forecast": forecast,
        "hypothesis": hypothesis,
        "thesis_evidence": thesis_evidence,
        "pareto_points": pareto_points,
        "monte_carlo_air": mc_air,
        "policy_air": policy_air,
        "policy_sea": policy_sea,
        "policy_hk_blocked": policy_hk_blocked,
        "stores": stores,
        "store_products": store_products,
        "offers": offers,
        "order": sample_order,
        "payment": sample_payment,
        "shipment": sample_shipment,
        "approvals": seed_approvals,
        "revenue_lines": business_model_revenue_lines,
    }
