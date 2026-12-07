# PAY MEX — Reporte Visual E2E (15/15 Capturas Verificadas)

Todas las capturas fueron generadas mediante Chromium real (`scripts/e2e_playwright_audit.py`, `1440×920` desktop y `430×900` móvil, WebGL SwiftShader activo) contra `http://127.0.0.1:8000` sobre el build final (`index-9fZrdFXc.js`), con **0 errores de consola**, **0 excepciones de página** y **0 errores HTTP 5xx**.

| # | Archivo | Vista / Capacidad Auditada | Resultado Visual |
|---:|---|---|---|
| 1 | `docs/screenshots/01_orchestrator_overview.png` | Orquestador + Cerebro Neural 3D + Switcher DEMO/LIVE | PASS — Hemisferios izquierdo (cian) y derecho (violeta), núcleo `AG-00`, enlaces curvos, badges `Groq: CONECTADA` y `Tavily: CONECTADA`, y `.mobile-only-helper` oculto en desktop |
| 2 | `docs/screenshots/02_brain_rotated_perspective2.png` | Cerebro Neural 3D (`Vista lateral`) | PASS — Rotación orbital suave con profundidad esférica, anillos del cuerpo calloso y sin traslape de etiquetas |
| 3 | `docs/screenshots/03_brain_zoom_selected_node.png` | Foco interactivo sobre nodo `AG-25` | PASS — Enfoque al nodo `Landed Cost Calculator`, 11 conexiones resaltadas y ficha completa de entradas/salidas/permisos |
| 4 | `docs/screenshots/04_agent_detail_and_catalog.png` | Modal Catálogo completo 33 + 13 | PASS — Tabla de los 33 agentes (`AG-00..AG-32`) y los 13 subagentes efímeros Deep Agents (`SUB-SUP-DISC`..`SUB-WEB-INT`) con conteo consistente `13/13` |
| 5 | `docs/screenshots/05_multi_agent_connections_audit.png` | Modo Auditoría (`AG-00`) | PASS — Enlaces de control y validación destacados con leyenda por tipo de vínculo (`datos`, `control`, `validacion`, `dependencia`, `delegacion DeepAgents`) |
| 6 | `docs/screenshots/06_dag_langgraph_deep_agents_running.png` | Pipeline DAG LangGraph + Time-Travel | PASS — Etapas del grafo, Time-Travel Audit Scrubber (`Paso 1 / 9`), telemetría de corrida y estado honesto de conectores |
| 7 | `docs/screenshots/07_top_influencers_panel.png` | Panel Top Influencers & Minería 8 Categorías | PASS — Ranking multicriterio por intención (`@mateo.techwear`, `@valeria.urbanmx`), deduplicación SHA-256 (`14/15`) y disposición de precio (`$1377 MXN`) |
| 8 | `docs/screenshots/08_radar_mexico_32_states.png` | Radar de México (32 Entidades Federativas) | PASS — Coropleta SVG geográfica proporcional de los 32 estados, separación limpia `CDMX`/`MEX` y control de sesgo muestral |
| 9 | `docs/screenshots/09_chaqueta_geo_hypothesis_epistemic_lens.png` | Producto + Hipótesis + Lente Epistémica ON | PASS — Forecast 7/14/30d condicionado, validación 10 puntos, tesis, argumentos a favor/en contra y criterios de invalidación |
| 10 | `docs/screenshots/10_asia_suppliers_comparator.png` | Comparador de Proveedores Asiáticos | PASS — Normalización EXW/FOB/CIF a FOB equivalente, KYC explícito, calificación de muestra AQL y estados declarados |
| 11 | `docs/screenshots/11_landed_cost_whatif_30d_gate.png` | Landed Cost MX (16 rubros) + Compuerta `<30d` | PASS — Desglose completo (`MX-SAT-LIGIE-2026.1`), Monte Carlo 500 corridas y bloqueo `BLOQUEADO — POR CONFIRMAR` en Marítimo LCL (`35-46d`) |
| 12 | `docs/screenshots/12_merchant_store_sync.png` | Vista para Comerciantes & Aprobaciones HITL | PASS — Conectores Shopify/WooCommerce (DEMO) / Magento, borradores sujetos a HITL y 3 solicitudes pendientes de aprobación |
| 13 | `docs/screenshots/13_consumer_mobile_view.png` | Vista Móvil Pay Mex (`430×900`) | PASS — Layout móvil sin desbordamiento horizontal, aviso `DEMO - DATOS SIMULADOS` y comparativa Aéreo vs Marítimo |
| 14 | `docs/screenshots/14_fde_studio_sdd_l4.png` | Pay Mex FDE Studio (YC + SDD Nivel 4) | PASS — Estado `VERIFIED PASS · 0 errores · 11/11 invariantes`, 5 Compuertas (`Gate 1..Gate 5`), Shadow Render `<10 ms`, pipeline AST y Sandbox aislado |
| 15 | `docs/screenshots/15_live_tavily_web_intelligence.png` | Modo LIVE Web Intelligence (`Tavily + Groq 120B`) | PASS — Dossier en vivo para `"termo acero inoxidable aislado mayoreo"`, Invariante `#11` (`LIVE vs DEMO`), `ventas no verificadas`, proveedores `verificación pendiente` y 16 evidencias web (`HECHO OBSERVADO` + URLs reales) |

### Detalle de Inspección Visual — Modo LIVE (Captura 15)
- Se verificó el encuadre limpio con `scroll-margin-top` global para que el banner superior (`Invariante #11: Separación Estricta LIVE vs DEMO`, `LIVE WEB INTELLIGENCE · TAVILY + GROQ 120B`, `ventas no verificadas` y contador `Tavily calls`) quede completamente visible debajo de la barra superior fija.
- Toda evidencia web recuperada por `PayMexTavilyGateway` muestra su dominio real, etiqueta `HECHO OBSERVADO`, enlace clickable (`Abrir`) y estado de caché (`CACHE HIT`), separada explícitamente de la `INFERENCIA` del modelo y la `ESTIMACIÓN DEL MODELO` del Landed Cost preliminar (`$678.83 MXN/u`, política `WAIT`).
