# FASE 0 — Diagnóstico Técnico y Plan de Evolución Incremental
**Repositorio:** `luiszetina-py/Demo_VC` (rama `main`)  
**Commit base:** `491b8a0 Initial commit`  
**Fecha de auditoría:** 2026-12-06

---

## 1. Diagnóstico del Estado Inicial del Repositorio

1. **Árbol de archivos inicial:**
   - `README.md` (9 bytes, contenido: `# Demo_VC`)
   - `.git/` (rama `main` sincronizada con `origin/main`)
   - No existía código previo de frontend, backend, base de datos, agentes ni conectores.
2. **Entorno de ejecución disponible en VM:**
   - Python `3.12.16` (`pip`, `uv`, `poetry`), Node.js `v22.23.5` (`npm 12.2.2`, `pnpm`, `yarn`)
   - Google Chrome (`/usr/bin/google-chrome`) + Playwright `1.65.2`
   - Conectividad verificada a Groq API (`GET /openai/v1/models` HTTP `200`, modelo `openai/gpt-oss-120b` disponible entre 11 modelos activos).
3. **Brechas identificadas frente a la arquitectura objetivo:**
   - Ausencia total de capa de seguridad/secretos (`.gitignore`, `.env`, defensa contra prompt injection, audit ledger).
   - Ausencia de contratos tipados de dominio (32 entidades base + 3 entidades SDD-L4).
   - Ausencia de motores deterministas (Landed Cost México, compuerta `<30 días`, Policy `BUY/WAIT/NEGOTIATE`, Frontera de Pareto, Monte Carlo, Scoring 0-100, ML evaluation con 6 baselines).
   - Ausencia de orquestación LangGraph (`StateGraph` + `Send()` paralelo + checkpointer + `interrupt()` HITL) y `LangChain Deep Agents` (`create_deep_agent` + subagentes efímeros) conectados a `ChatGroq(model="openai/gpt-oss-120b")`.
   - Ausencia de interfaz WebGL 3D (Three.js), Radar 32 estados de México, Pay Mex FDE Studio (YC Dynamic Software Interfaces + SDD Nivel 4), experiencia Consumidor móvil y experiencia Comerciante.

---

## 2. Qué se Preserva Intacto y Plan de Evolución Incremental

- **Preservación:** Se conserva la rama `main` y la raíz documental (`README.md` se evoluciona preservando referencia al repositorio `Demo_VC`). Toda nueva capacidad se organiza limpiamente en `backend/`, `frontend/` y `docs/`.
- **Seguridad de arranque:** Se configuró `.gitignore` ANTES de crear `.env`, aislando `GROQ_API_KEY` exclusivamente del lado servidor, más `.env.example` con placeholders seguros.

### Plan Incremental (Fases 1 a 6)
| Fase | Alcance | Compuerta de Verificación |
| :--- | :--- | :--- |
| **Fase 0** | Inspección repo, `.gitignore`, `.env`, `.env.example`, verificación `/openai/v1/models` Groq `openai/gpt-oss-120b`, instalación `backend/.venv` y `frontend/node_modules`. | `.env` ignorado por Git, Groq HTTP 200. |
| **Fase 1** | 32 entidades + 3 entidades SDD-L4, motores deterministas (Landed Cost, `<30d`, Pareto/Monte Carlo, `BUY/WAIT/NEGOTIATE`, Scoring, Baselines), `ChatGroq` con semáforo/backoff/structured output, 33 agentes (`AG-00`..`AG-32`), LangGraph `StateGraph` + `DeepAgents`, Audit Ledger con hash encadenado y SQLite WAL. | Smoke test real Groq `openai/gpt-oss-120b` + LangGraph + DeepAgent + Pytest unitario. |
| **Fase 2** | Design system *Precision Obsidian Telemetry*, Cerebro Neuronal 3D real en Three.js (33 nodos + subagentes dinámicos + 5 vínculos + 9 estados + presets/audit/replay), Screen 1 (Orchestrator), Screen 3 (Radar 32 Estados México) y Seed Demo `"Chaqueta Geo 2026"` (`DEMO - DATOS SIMULADOS`). | `tsc --noEmit`, Vite build, render WebGL sin errores. |
| **Fase 3** | Sourcing Asiático multi-país, Landed Cost Matrix + What-If Simulator en vivo, `BUY/WAIT/NEGOTIATE`, Frontera de Pareto + Monte Carlo, 10-Point Product Validation, Hipótesis/Tesis y Top Influencers + Graph. | Tests deterministas + E2E API/UI. |
| **Fase 4** | **Pay Mex FDE Studio** (14 Primitivas Compartidas + Middleware AST + Compilador SDD Nivel 4 con 5 compuertas + Spec Diff + Shadow Sandbox + Rollback + 5 Presets), Experiencia Consumidor Móvil y Experiencia Comerciante (Shopify/Magento/WooCommerce DEMO con HITL). | Batería adversaria SDD-L4 + HITL interrupt/resume tests. |
| **Fase 5** | Self-Evolving Governance (11 pasos, 6 baselines, Challenger vs Champion, drift), Time-Travel Audit Scrubber, Glass-Box Epistemic Lens global y Executive Dossier + Bilingual RFQ Export. | Suite completa backend `0 failed`. |
| **Fase 6** | **Compuerta Cero Errores** (Groq live + Pytest + `tsc --noEmit` + Vite build + Playwright E2E 0 console/page/5xx errors + 14 capturas reales en `docs/screenshots/` + auditoría de secretos) y entregables A–H. | Aprobación 100% de todas las compuertas. |
