# PAY MEX — LIVING NEURAL BRAIN & SELF-EVOLVING SWARM ORCHESTRATOR
## Arquitectura Técnica Completa (Entregables A, B, C, E, G, H)

**Slogan:** *"From social signals to products at your door."*  
**Promesa:** *"Detectamos demanda emergente. Encontramos proveedores competitivos. Convertimos tendencias en operaciones comerciales."*  
**Stack Agéntico:** LangChain + LangGraph (`StateGraph`, `Send()`, `AsyncSqliteSaver`, `interrupt()`) + LangChain Deep Agents (`create_deep_agent`, `SubAgent`, `StateBackend`)  
**Proveedor LLM:** Groq Cloud — `openai/gpt-oss-120b` (`langchain-groq` / `ChatGroq`)  
**Web Intelligence en Tiempo Real:** Tavily Search API (`PayMexTavilyGateway`, servidor-only `TAVILY_API_KEY`)

---

## Entregable A — Diagnóstico Técnico y Brechas Resueltas
Véase también [`docs/phase0-diagnosis.md`](file:///home/antigravity/luiszetina-py/Demo_VC/docs/phase0-diagnosis.md).
- Estado base de `luiszetina-py/Demo_VC` (`491b8a0 Initial commit`): repositorio vacío (`README.md` con 9 bytes).
- Evolución aditiva sin regresiones:
  - `.gitignore` configurado antes que `.env`, aislando `GROQ_API_KEY` y `TAVILY_API_KEY` estrictamente en servidor.
  - 6 capas técnicas desplegadas limpiamente en `backend/` y `frontend/`, más pasarela gobernada `PayMexTavilyGateway` para **Modo LIVE Web Intelligence**.

---

## Entregable B — Arquitectura de 6 Capas, 33 Agentes Base y Enjambre Deep Agents

```mermaid
flowchart TB
    U["Usuario / Comerciante / CFO / Consumidor"] --> UI["Capa 6 · UI React + Three.js + 15 Primitivas Compartidas + FDE Studio"]
    UI --> SDD["SDD Nivel 4 · 5 Compuertas + 11 Invariantes + Rollback"]
    UI --> API["FastAPI REST + SSE + Rate Limit + Multi-Tenant"]
    API --> LG["Capa 3 · LangGraph StateGraph (AG-00)"]
    LG --> JIT["JITPlanCompilerNode (Pareto + Monte Carlo)"]
    JIT -->|Send() paralelo| B1["Rama Mercado MX (AG-01..08, AG-16 · Demo o Tavily Live)"]
    JIT -->|Send() paralelo| B2["Rama Influencers & 8-Cat Comentarios (AG-09..14 · Demo o Tavily Live)"]
    JIT -->|Send() paralelo| B3["Rama LangChain Deep Agents Sourcing (AG-21..27)"]
    B3 --> DA["create_deep_agent · Subagentes Efímeros (SUB-WEB-INT, KYC, QuoteNorm, Customs, Logistics)"]
    DA --> TV["PayMexTavilyGateway (max_results<=4, 650c, TTL 1800s, <untrusted_external_evidence>)"]
    B1 & B2 & B3 --> VER["Capa 5 · DeterministicVerifierNode (AG-31, T=0.0)"]
    VER --> CRIT["CriticNode (AG-20)"]
    CRIT --> HITL["HITLApprovalGateNode (interrupt() persistente)"]
    HITL --> GEN["GeneratorNode (AG-19) -> Audit Ledger SHA-256"]
    LG --> LLM["Capa 4 · ChatGroq (openai/gpt-oss-120b) + Motores Deterministas Python"]
    LLM --> DB["Capa 1 & 2 · SQLite WAL (+ tavily_cache) + Grafo Comercial + Feature Store"]
```

### Seis Líneas Académicas Aplicadas (Rigor Epistémico)
*(Los estudios asiáticos se presentan estrictamente como investigación académica en optimización multiagente y cadenas de suministro; nunca como resultados propios ya logrados por Pay Mex.)*
1. **MARL Jerárquico & Curriculum Learning** (Dong et al., *Mechanical Sciences*, 2026) → Entrenamiento progresivo en simulador aislado.
2. **GNN + MARL Topologías Cambiantes** (Li et al., *Computers & Industrial Engineering*, 2026) → Grafo versionado con procedencia.
3. **MARL Descentralizado Multinivel HAPPO** (Liu, Hu, Peng & Yang, *POM*, 2025) → Coordinación pronóstico–compra–proveedor–almacén–logística.
4. **AgentFlow** (Li et al., Stanford, ICLR 2026 Oral) → Separación `Planner → Executor → Verifier → Generator` sin autocalificación LLM.
5. **AI Metropolis** (Xie et al., Stanford, MLSys 2025) → Ejecución asíncrona en DAG paralelo (`Send()`) con idempotencia y SLA.
6. **Agent JIT Compilation** (Winston et al., Stanford, ICML 2026) → Compilación JIT de planes alternativos + Monte Carlo + selección ajustada por riesgo.

### Catálogo de los 33 Agentes Base (`AG-00`–`AG-32`) + 13 Subagentes Efímeros
- **Núcleo:** `AG-00` Meta-Orchestrator / Pay Mex Brain
- **Capa A (Mercado y Señales):** `AG-01` Social Listening, `AG-02` TikTok, `AG-03` Instagram, `AG-04` Facebook/Community, `AG-05` YouTube/Video, `AG-06` Marketplace Demand, `AG-07` Search Intent, `AG-08` Mexican Consumer Language.
- **Capa B (Influencers y Comentarios):** `AG-09` Creator Discovery, `AG-10` Influencer Quality & Authenticity, `AG-11` Comment Mining, `AG-12` Purchase Intent Classifier, `AG-13` Sentiment & Objection, `AG-14` Viral Diffusion.
- **Capa C (Producto y Pronóstico):** `AG-15` Entity Resolution, `AG-16` Product Trend Scoring, `AG-17` Seasonality, `AG-18` Demand Forecasting (7/14/30d), `AG-19` Hypothesis & Thesis Generator, `AG-20` Product Risk & Saturation.
- **Capa D (Sourcing Asiático):** `AG-21` Asia Supplier Discovery, `AG-22` Supplier KYC, `AG-23` Price & MOQ (Incoterms normalizados), `AG-24` Quality & Specs, `AG-25` Landed Cost Calculator.
- **Capa E (Comercio y Entrega):** `AG-26` Logistics Route Optimizer, `AG-27` Delivery Promise Validator (`<30d`), `AG-28` Store Integration, `AG-29` Catalog & Listing, `AG-30` Commercial Offer & Checkout.
- **Capa F (Gobernanza y Aprendizaje):** `AG-31` Evidence, Compliance & Audit Sentinel, `AG-32` Learning, Evaluation & Model Governance.
- **13 Subagentes Efímeros Deep Agents:** `SUB-SUP-DISC`, `SUB-KYC`, `SUB-QUOTE-NORM`, `SUB-QUALITY`, `SUB-MOQ-NEG`, `SUB-INCOTERMS`, `SUB-FX-VOL`, `SUB-CUSTOMS`, `SUB-LOGISTICS`, `SUB-RISK-IP`, `SUB-EVIDENCE`, `SUB-SDD-L4`, `SUB-WEB-INT` (*Web Intelligence Tavily*).

---

## Entregable C — Modelo de Datos (32 + 3 Entidades) y Contratos API
- **32 Entidades Core** (`backend/app/schemas/entities.py`): `TrendSignal`, `SocialPost`, `Creator`, `Comment`, `CommentIntent`, `Product`, `ProductVariant`, `ProductEntityMatch`, `TrendScore`, `Forecast`, `Hypothesis`, `ThesisEvidence`, `Supplier`, `SupplierVerification`, `SupplierQuote`, `ProductSample`, `LandedCostEstimate`, `LogisticsQuote`, `DeliveryEstimate`, `StoreConnection`, `StoreProduct`, `CommercialOffer`, `Order`, `Payment`, `Shipment`, `AgentRun`, `AgentTask`, `AgentEvidence` (extendido con metadatos `TAVILY_SEARCH_API`, URL/dominio, `epistemic_status="HECHO OBSERVADO"`, `cache_hit`, `mode`), `ModelVersion`, `ModelEvaluation`, `Approval`, `AuditEvent`.
- **3 Entidades SDD-L4** (`backend/app/schemas/sdd.py`): `WorkspaceSpec` (11 invariantes con `preserve_live_vs_demo_distinction` y `preserve_source_urls_provenance`), `WorkspaceSnapshot`, `MiddlewarePipelineSpec`.
- **Endpoints REST + SSE** (`backend/app/api/routes.py`): `/api/health/llm`, `/api/health/connectors`, `/api/overview`, `/api/agents`, `/api/connectors`, `/api/trends/scan` (`mode="demo"|"live"`, `quantity`), `/api/trends`, `/api/trends/{trend_id}`, `/api/products/{product_id}/source`, `/api/products/{product_id}/landed-cost`, `/api/products/{product_id}/simulate-what-if`, `/api/products/{product_id}/dossier`, `/api/offers`, `/api/approvals`, `/api/approvals/{approval_id}/decide`, `/api/stores/connect`, `/api/stores/{store_id}/recommendations`, `/api/models/evaluate`, `/api/agent-runs/{run_id}`, `/api/agent-runs/{run_id}/stream`, `/api/audit-ledger`, `/api/sdd/workspaces`, `/api/sdd/compile`, `/api/sdd/workspaces/{id}/apply`, `/api/sdd/workspaces/{id}/rollback`.

---

## Entregable G — Matriz Honesta de Integraciones y Riesgos
| Conector / Módulo | Estado Real | Alcance / Riesgo y Mitigación |
| :--- | :--- | :--- |
| Groq Cloud (`openai/gpt-oss-120b`) | `CONECTADA` | Verificado `/openai/v1/models` HTTP 200. Mitigación 429: semáforo concurrencia + backoff acotado + fallback determinista. |
| Tavily Search API (`PayMexTavilyGateway`) | `CONECTADA` | Solo fuentes web públicas en Modo LIVE. `max_results<=4`, `include_raw_content=False`, snippet `<=650c`, caché TTL `1800s`, tope `12` llamadas/corrida, sanitización anti-prompt-injection y etiquetado `HECHO OBSERVADO`. |
| TikTok Research / Meta IG / YouTube v3 | `DEMO` | Simulación etiquetada `DEMO - DATOS SIMULADOS`; requiere tokens OAuth oficiales en producción. Cero scraping. |
| Search Intent MX / Marketplaces MX | `SIMULACIÓN` / `REQUIERE INTEGRACIÓN` | Cobertura y sesgo muestral visibles por estado; cero datos inventados. |
| Shopify / WooCommerce / Magento | `DEMO` / `REQUIERE INTEGRACIÓN` | Flujo de 11 pasos operativo en modo DEMO con bloqueo HITL obligatorio antes de publicar. |
| Sourcing Asiático & Logística/Aduana | `SIMULACIÓN` / `LIVE (KYC Pendiente)` | Proveedores públicos descubiertos en vivo quedan obligatoriamente en `'proveedor identificado — verificación pendiente'`; compuerta estricta `<30 días`. |
| Pagos Regulados (SPEI / Tarjeta) | `PENDIENTE` | Módulo desacoplado sin criptoactivos (`uses_crypto=False`); ejecución bloqueada sin aprobación humana. |

---

## Entregable H — Operación Local y Producción
1. Configurar `.env` en la raíz a partir de `.env.example` con `GROQ_API_KEY`, `GROQ_MODEL=openai/gpt-oss-120b` y `TAVILY_API_KEY`.
2. Iniciar Backend FastAPI:
   ```bash
   backend/.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
   ```
3. Iniciar Frontend Vite (o servir `frontend/dist` directamente desde FastAPI en `:8000`):
   ```bash
   npm --prefix frontend run build
   npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
   ```
4. Ejecutar Compuerta Cero Errores:
   ```bash
   backend/.venv/bin/pytest backend/tests -v
   npm --prefix frontend run build && npm --prefix frontend run lint
   ```
