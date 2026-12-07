"""Decoupled Connector Registry with Honest Status & Compliance Disclosure (Rule #5 & #8)."""

from __future__ import annotations

from typing import Any
from app.schemas.entities import ConnectorStatus


def get_connectors_registry() -> list[dict[str, Any]]:
    """
    Rule #8: Every connector carries its truthful operational status.
    Never claim a connector is working in production unless tested with real credentials.
    """
    return [
        {
            "id": "conn_groq_llm",
            "name": "Groq Cloud · openai/gpt-oss-120b (ChatGroq)",
            "category": "Motor Cognitivo LLM",
            "status": ConnectorStatus.CONECTADA.value,
            "auth_type": "Server-side Bearer (.env)",
            "tos_compliance": "Uso directo API oficial Groq /openai/v1; cero exposición en cliente.",
            "tested": True,
        },
        {
            "id": "conn_tavily_search",
            "name": "Tavily Search API (TAVILY_SEARCH_API)",
            "category": "Live Web Intelligence",
            "status": ConnectorStatus.CONECTADA.value,
            "auth_type": "Server-side API Key (.env) · TTL Cache 1800s · Max 12 calls/run",
            "tos_compliance": "Solo fuentes web públicas indexadas; sanitizado anti-prompt-injection y etiquetado HECHO OBSERVADO.",
            "tested": True,
        },
        {
            "id": "conn_tiktok_research",
            "name": "TikTok Research / Display API",
            "category": "Señales Sociales",
            "status": ConnectorStatus.DEMO.value,
            "auth_type": "OAuth 2.0 App Key (pendiente credenciales producción)",
            "tos_compliance": "Solo API oficial autorizada; cero scraping prohibido.",
            "tested": False,
        },
        {
            "id": "conn_meta_instagram",
            "name": "Meta / Instagram Graph API",
            "category": "Señales Sociales & Creadores",
            "status": ConnectorStatus.DEMO.value,
            "auth_type": "OAuth 2.0 Business Token",
            "tos_compliance": "Solo cuentas públicas/insights autorizados; respeta rate limits.",
            "tested": False,
        },
        {
            "id": "conn_youtube_data",
            "name": "YouTube Data API v3",
            "category": "Video Commerce & Comentarios",
            "status": ConnectorStatus.DEMO.value,
            "auth_type": "API Key / OAuth 2.0",
            "tos_compliance": "Cuota oficial YouTube API Services.",
            "tested": False,
        },
        {
            "id": "conn_google_trends",
            "name": "Search Intent Signals (México)",
            "category": "Intención de Búsqueda",
            "status": ConnectorStatus.SIMULACION.value,
            "auth_type": "Agregado regional autorizado",
            "tos_compliance": "Agregación por entidad federativa; sin datos personales.",
            "tested": False,
        },
        {
            "id": "conn_marketplaces_mx",
            "name": "Marketplaces Autorizados MX",
            "category": "Referencia de Precio & Oferta",
            "status": ConnectorStatus.REQUIERE_INTEGRACION.value,
            "auth_type": "Partner API OAuth",
            "tos_compliance": "Integración desacoplada pendiente de llaves de partner.",
            "tested": False,
        },
        {
            "id": "conn_shopify_admin",
            "name": "Shopify Admin API (2026-01)",
            "category": "Tienda Comerciante",
            "status": ConnectorStatus.DEMO.value,
            "auth_type": "OAuth 2.0 Scoped Store Token",
            "tos_compliance": "Publicación en tienda exige aprobación humana (HITL) explícita.",
            "tested": True,
        },
        {
            "id": "conn_woocommerce_rest",
            "name": "WordPress / WooCommerce REST API v3",
            "category": "Tienda Comerciante",
            "status": ConnectorStatus.DEMO.value,
            "auth_type": "Consumer Key / Secret OAuth",
            "tos_compliance": "Solo crea borradores hasta aprobación humana.",
            "tested": True,
        },
        {
            "id": "conn_magento_adobe",
            "name": "Magento / Adobe Commerce REST API",
            "category": "Tienda Comerciante",
            "status": ConnectorStatus.REQUIERE_INTEGRACION.value,
            "auth_type": "Adobe IMS OAuth 2.0",
            "tos_compliance": "Conector listo para vincular endpoint corporativo.",
            "tested": False,
        },
        {
            "id": "conn_asia_sourcing_kyc",
            "name": "Sourcing Asiático, KYC & Cotizaciones",
            "category": "Abastecimiento & Verificación",
            "status": ConnectorStatus.SIMULACION.value,
            "auth_type": "Partner Registry + Verificación Documental",
            "tos_compliance": "Proveedores ficticios etiquetados DEMO; KYC estricto.",
            "tested": True,
        },
        {
            "id": "conn_logistics_customs",
            "name": "Forwarders, Aduanas México (SAT/LIGIE) & Tracking",
            "category": "Logística & Cumplimiento",
            "status": ConnectorStatus.SIMULACION.value,
            "auth_type": "Freight API + Motor Fiscal MX-SAT-LIGIE-2026.1",
            "tos_compliance": "Cálculo determinista transparente; compuerta <30 días obligatoria.",
            "tested": True,
        },
        {
            "id": "conn_regulated_payments",
            "name": "Pagos Regulados Desacoplados (SPEI / Tarjeta)",
            "category": "Pagos (Cero Criptoactivos)",
            "status": ConnectorStatus.PENDIENTE.value,
            "auth_type": "PSP Regulado CNBV/Banxico (Módulo Opcional)",
            "tos_compliance": "Bitcoin/stablecoins NO requeridos; ejecución bloqueada sin HITL.",
            "tested": False,
        },
    ]
