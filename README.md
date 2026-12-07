# Demo_VC — PAY MEX: Living Neural Brain & Self-Evolving Swarm Orchestrator

> *"From social signals to products at your door."*  
> *"Detectamos demanda emergente. Encontramos proveedores competitivos. Convertimos tendencias en operaciones comerciales."*

Evolución completa del repositorio `luiszetina-py/Demo_VC` hacia una infraestructura multiagente ejecutable, tipada y auditable basada en **LangChain + LangGraph + LangChain Deep Agents**, **Groq Cloud (`openai/gpt-oss-120b`)**, **YC Dynamic Software Interfaces (FDE Studio)** y **SDD Nivel 4**.

---

## Capacidades Nucleares Implementadas

1. **Orquestación Multiagente (LangGraph + Deep Agents + Groq `openai/gpt-oss-120b`) + Tavily Real-Time Web Intelligence:**
   - Grafo `StateGraph` (`PlannerNode` → `JITPlanCompilerNode` → `Parallel Send() DAG` → `DeterministicVerifierNode` → `CriticNode` → `HITLApprovalGateNode (interrupt())` → `GeneratorNode`).
   - Pasarela centralizada [`PayMexTavilyGateway`](file:///home/antigravity/luiszetina-py/Demo_VC/backend/app/agents/tavily_gateway.py) con caché TTL SQLite (`1800s`), tope estricto (`12` llamadas/corrida), truncado TPM (`max_results<=4`, `<=650` caracteres), sanitización anti-prompt-injection y separación estricta **Modo DEMO (`Chaqueta Geo 2026`)** vs **Modo LIVE Web Intelligence (Tavily + Groq 120B)**.
   - Harness `create_deep_agent` con 13 subagentes efímeros aislados (incluyendo `SUB-WEB-INT` / `web-intelligence-subagent`, `Quote Normalizer`, `KYC & Delivery Gate Verifier`) y herramientas deterministas Python.
2. **Motores Deterministas (Cero Aritmética en LLM):**
   - Motor fiscal y Landed Cost México (`MX-SAT-LIGIE-2026.1`) con los 16 rubros transparentes y normalización obligatoria `EXW / FOB / CIF / DDP`.
   - Compuerta estricta `<30 días` (`por confirmar` en ausencia de evidencia completa).
   - Transaction Optimizer multiobjetivo: Frontera de Pareto, simulación Monte Carlo y política `BUY / WAIT / NEGOTIATE` (6 acciones + bloqueos duros).
   - Trend Momentum Score y Product Opportunity Score (0–100) + taxonomía de 8 categorías de comentarios + evaluación científica contra 6 baselines sin fuga de datos.
3. **Pay Mex FDE Studio (YC Dynamic Interfaces + SDD Nivel 4):**
   - **15 Primitivas Compartidas** aisladas con `ErrorBoundary` (incluyendo `TavilyLiveEvidenceFeed`) + Safe Middleware Pipeline AST.
   - Compilador formal de 5 compuertas que verifica esquema, grid responsivo, contraste WCAG AA y los **11 Invariantes Duros** (incluyendo preservación LIVE vs DEMO y URLs reales), con *Shadow Sandbox*, *Spec Diff*, 5 Presets FDE y *Rollback* en 1 clic.
4. **Cerebro Neuronal 3D (Three.js WebGL) & Coropleta Geográfica 32 Estados México:**
   - Anatomía 3D con dos hemisferios cerebrales, tractos neuronales curvos, etiquetas flotantes de nodos clave (`AG-00`–`AG-32`, `SUB-WEB-INT`), 5 tipos de vínculo y 9 estados, controles 360°, más mapa coroplético SVG de los 32 estados de México y vistas móvil consumidor/comerciante.

---

## Arranque Rápido Local

### 1. Variables de Entorno (Solo Servidor)
```bash
cp .env.example .env
# Configurar GROQ_API_KEY y TAVILY_API_KEY en .env (nunca exponer en frontend ni en Git)
```

### 2. Backend (FastAPI + LangGraph + Deep Agents)
```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
backend/.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### 3. Frontend (React + TypeScript + Three.js)
```bash
npm --prefix frontend install
npm --prefix frontend run build
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

### 4. Compuerta de Verificación Cero Errores
```bash
backend/.venv/bin/pytest backend/tests -v
npm --prefix frontend run build && npm --prefix frontend run lint
```

---

## Documentación Técnica
- [Diagnóstico Fase 0](docs/phase0-diagnosis.md)
- [Arquitectura, Contratos API (32+3 Entidades), Conectores y Operación](docs/architecture.md)
- [Reporte de 15 Capturas Reales E2E](docs/screenshots-report.md)
- [Evidencia Verificada Compuerta Cero Errores](docs/verification-evidence.md)