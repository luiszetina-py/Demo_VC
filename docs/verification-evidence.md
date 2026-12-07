# PAY MEX — Evidencia de Verificación (Fases 0–7 + Fallback TPD + Vercel/Cloud)

Este documento registra únicamente comandos ejecutados directamente y resultados observables en este entorno tras integrar **Tavily Web Intelligence**, **Invariante SDD-L4 #11 (`LIVE vs DEMO`)**, pulido visual WebGL/SVG, **fallback ordenado ante 429 TPD** en Groq y **preparación limpia para Vercel + Render/Docker**.

---

## 1. Suite de Pruebas Backend (`pytest`)

- **Comando:** `backend/.venv/bin/pytest backend/tests -v --tb=short`
- **Resultado observado:** **`19 passed in 164.98s (0:02:44)`** (`0` fallos, `0` omitidos)

| Suite | Casos | Resultado | Observación verificada |
|---|---|---:|---|
| `test_api_integration.py` | `2/2` (`test_all_rest_endpoints_smoke`, `test_cloud_cors_and_ephemeral_tmp_storage`) | PASSED | Todos los endpoints REST operativos, CORS `*.vercel.app` / `ALLOWED_ORIGINS` y redirección `/tmp` bajo `VERCEL`/`READONLY_FS` |
| `test_deterministic_engines.py` | `5/5` (Incoterms, 16 rubros, `<30d`, Política, Scoring/MC/6 baselines) | PASSED | Cero aritmética delegada a LLM |
| `test_groq_smoke.py` | `3/3` (`test_live_groq_healthcheck_and_structured_output`, `test_live_deep_agents_and_langgraph_run`, `test_groq_tpd_429_ordered_fallback_sequence`) | PASSED | Conexión real Groq `openai/gpt-oss-120b`, DeepAgents + LangGraph en vivo, y fallback ordenado ante 429 TPD (`120b → 20b → llama-3.1-8b-instant`) con registro honesto de `model_used` |
| `test_sdd_adversarial.py` | `3/3` (bloqueo adversario, unlock bloqueado, compile/apply/rollback) | PASSED | `11/11` invariantes activos incl. `#11 LIVE vs DEMO` |
| `test_security_and_hitl.py` | `3/3` (prompt-injection/XSS, ledger SHA-256, HITL interrupt/resume) | PASSED | Integridad criptográfica SHA-256 y compuerta humana |
| `test_tavily_and_live_mode.py` | `3/3` (`test_tavily_gateway_tpm_guard_sanitization_cache_and_budget`, `test_connectors_health_endpoint_live`, `test_live_trends_scan_end_to_end`) | PASSED | `max_results<=4`, snippet `<=650c`, `/api/health/connectors` y escaneo LIVE end-to-end |

---

## 2. Build de Producción & Linter Frontend

- **Comando:** `npm --prefix frontend run build && npm --prefix frontend run lint`
- **Resultado observado:** Exit code `0`
- **Artefactos compilados:**
  - `✓ 2244 modules transformed` en `1.60s`
  - `dist/index.html` (`1.03 kB`)
  - `dist/assets/index-DJB8ictM.css` (`7.87 kB`)
  - `dist/assets/index-BwDnrnZl.js` (`373.77 kB`)
  - `dist/assets/three-BTiHtvl4.js` (`576.48 kB`)
- **ESLint:** `eslint .` finalizó con **0 errores y 0 advertencias**.

---

## 3. Auditoría E2E en Navegador Real (Playwright + Chromium WebGL)

- **Comando E2E:** `/opt/pyenv/shims/python scripts/e2e_playwright_audit.py`
- **Resultado observado:** Exit code `0` (`15/15` capturas generadas, `console_errors: []`, `page_errors: []`, `server_5xx: []`).

---

## 4. Preparación Nube & Higiene de Credenciales

- **Frontend Vercel:** `frontend/src/api/client.ts` parametrizado con `VITE_API_BASE_URL`, `frontend/vercel.json` y `vercel.json` raíz con rewrites SPA excluyendo `/api/*`.
- **Backend Cloud (`296 MB` `site-packages` + SSE):** `Dockerfile`, `.dockerignore` y `render.yaml` listos para Render/Railway, CORS por `ALLOWED_ORIGINS` + regex `*.vercel.app` y almacenamiento SQLite en `/tmp` bajo `VERCEL`/`READONLY_FS`.
- **Seguridad Git:** `.env` confirmado como ignorado en `.gitignore` (`git check-ignore -v .env`) y `0` fugas de credenciales reales ni en staging ni en el bundle (`OK_ZERO_SECRETS_IN_STAGING`).
