"""Playwright Real-Browser E2E Audit & 14 Screenshots Capture for PAY MEX."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8000"
SCREENSHOT_DIR = Path(__file__).resolve().parents[1] / "docs" / "screenshots"


def main() -> int:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []
    page_errors: list[str] = []
    server_5xx: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
            ],
        )
        context = browser.new_context(viewport={"width": 1440, "height": 920})
        page = context.new_page()

        page.on(
            "console",
            lambda msg: console_errors.append(msg.text)
            if msg.type == "error"
            else None,
        )
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: server_5xx.append(f"{resp.status} {resp.url}")
            if resp.status >= 500
            else None,
        )

        # Load app and wait for Groq health + Overview hydration
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_selector("canvas", timeout=15000)
        page.wait_for_timeout(1200)

        # Check WebGL canvas is rendered with actual dimensions
        canvas_box = page.locator("canvas").first.bounding_box()
        assert canvas_box and canvas_box["width"] > 200 and canvas_box["height"] > 200, (
            f"WebGL canvas bounding box invalid: {canvas_box}"
        )

        # 1. Vista general: Cerebro 3D y Dashboard fusionados
        page.screenshot(path=str(SCREENSHOT_DIR / "01_orchestrator_overview.png"), full_page=False)

        # 2. Cerebro 3D rotado a segunda perspectiva
        page.get_by_role("button", name="Vista lateral").click()
        page.wait_for_timeout(900)
        page.screenshot(path=str(SCREENSHOT_DIR / "02_brain_rotated_perspective2.png"), full_page=False)

        # 3. Zoom en nodo seleccionado (AG-25 Landed Cost Calculator)
        page.get_by_role("button", name="AG-25", exact=True).click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(1000)
        page.screenshot(path=str(SCREENSHOT_DIR / "03_brain_zoom_selected_node.png"), full_page=False)

        # 4. Ficha de agente abierta + catálogo 33 agentes
        page.locator("#btn-agent-catalog").click()
        page.wait_for_selector("[role='dialog']", timeout=8000)
        page.wait_for_timeout(400)
        page.screenshot(path=str(SCREENSHOT_DIR / "04_agent_detail_and_catalog.png"), full_page=False)
        page.get_by_role("button", name="Cerrar").click()
        page.wait_for_timeout(300)

        # 5. Conexiones de múltiples agentes resaltadas por tipo de vínculo (Modo auditoría + AG-00)
        page.get_by_role("button", name="AG-00", exact=True).click()
        page.get_by_role("button", name="Modo auditoría").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(1000)
        page.screenshot(path=str(SCREENSHOT_DIR / "05_multi_agent_connections_audit.png"), full_page=False)
        page.get_by_role("button", name="Modo auditoría").click()

        # 6. Pipeline y DAG (LangGraph + Deep Agents) en ejecución / telemetría
        dag_section = page.locator("text=Orquestación LangGraph + Deep Agents en Vivo").locator("..")
        page.get_by_role("button", name="Corrida Rápida Determinista").click()
        page.wait_for_timeout(1400)
        dag_section.scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(SCREENSHOT_DIR / "06_dag_langgraph_deep_agents_running.png"), full_page=False)

        # 7. Panel Top Influencers
        page.locator("#nav-tab-influencers").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOT_DIR / "07_top_influencers_panel.png"), full_page=False)

        # 8. Panel Productos en Tendencia / Radar de México (32 Estados)
        page.locator("#nav-tab-radar").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOT_DIR / "08_radar_mexico_32_states.png"), full_page=False)

        # 9. Producto "Chaqueta Geo 2026" con Hipótesis, Tesis y Lente Epistémica activada
        page.locator("#btn-epistemic-lens").click()
        page.locator("#nav-tab-product").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(600)
        page.screenshot(path=str(SCREENSHOT_DIR / "09_chaqueta_geo_hypothesis_epistemic_lens.png"), full_page=False)

        # 10. Comparador de proveedores asiáticos
        sup_panel = page.locator("section.panel", has_text="Comparador de Proveedores Asiáticos").first
        sup_panel.evaluate("el => el.scrollIntoView({ behavior: 'instant', block: 'start' })")
        page.wait_for_timeout(450)
        page.screenshot(path=str(SCREENSHOT_DIR / "10_asia_suppliers_comparator.png"), full_page=False)

        # 11. Costo puesto en México + Simulador What-If + Validación <30 días (switch to Marítimo LCL to trigger block)
        route_select = page.get_by_label("Ruta Logística")
        route_select.scroll_into_view_if_needed()
        route_select.select_option("maritimo_lcl")
        page.wait_for_timeout(900)
        assert page.locator("text=BLOQUEADO — POR CONFIRMAR").count() >= 1, (
            "Expected <30d gate block message on Marítimo LCL"
        )
        page.screenshot(path=str(SCREENSHOT_DIR / "11_landed_cost_whatif_30d_gate.png"), full_page=False)

        # Turn off epistemic lens for remaining views
        page.locator("#btn-epistemic-lens").click()

        # 12. Vista de Comerciante y conexión de tienda
        page.locator("#nav-tab-merchant").click()
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOT_DIR / "12_merchant_store_sync.png"), full_page=False)

        # 13. Vista móvil ("Ver como usuario de Pay Mex")
        page.locator("#nav-tab-consumer_mobile").click()
        page.set_viewport_size({"width": 430, "height": 900})
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOT_DIR / "13_consumer_mobile_view.png"), full_page=False)

        # Restore desktop viewport for FDE Studio + Control Room verification
        page.set_viewport_size({"width": 1440, "height": 920})

        # 14. Pay Mex FDE Studio (YC Dynamic Interfaces + SDD Nivel 4)
        page.locator("#nav-tab-fde_studio").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_selector("#btn-sdd-adversarial", timeout=10000)
        page.wait_for_timeout(400)
        # First verify adversarial attack blocks cleanly with 0 console/5xx errors
        page.locator("#btn-sdd-adversarial").click()
        page.wait_for_selector("#sdd-verification-report", timeout=10000)
        adv_text = page.locator("#sdd-verification-report").inner_text()
        assert "BLOCKED" in adv_text, f"Expected BLOCKED on adversarial prompt, got: {adv_text}"

        # Now compile valid CFO Margin Cockpit with Groq / SDD-L4 and apply
        page.locator("#btn-sdd-compile").click()
        page.wait_for_selector("#btn-sdd-apply", timeout=20000)
        page.wait_for_timeout(400)
        page.screenshot(path=str(SCREENSHOT_DIR / "14_fde_studio_sdd_l4.png"), full_page=False)
        page.locator("#btn-sdd-apply").click()
        page.wait_for_timeout(400)
        page.locator("#btn-sdd-rollback").click()
        page.wait_for_timeout(400)

        # Also visit Control Room & ML to verify zero errors across all 8 screens
        page.locator("#nav-tab-control_room").click()
        page.wait_for_timeout(600)

        # 15. MODO LIVE WEB INTELLIGENCE (Tavily + Groq 120B + DeepAgents)
        page.locator("#nav-tab-orchestrator").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_selector("#badge-tavily-health", timeout=10000)
        page.locator("#btn-mode-live").click()
        page.locator("#input-live-query").fill("termo acero inoxidable aislado mayoreo")
        page.locator("#btn-run-live-tavily").click()
        page.wait_for_selector("#live-tavily-dossier", timeout=45000)
        dossier_el = page.locator("#live-tavily-dossier")
        page.evaluate("() => document.getElementById('live-tavily-dossier')?.scrollIntoView({ behavior: 'instant', block: 'start' })")
        page.wait_for_timeout(600)
        dossier_txt = dossier_el.inner_text()
        assert "HECHO OBSERVADO" in dossier_txt, f"Expected HECHO OBSERVADO in live dossier: {dossier_txt[:200]}"
        assert "ventas no verificadas" in dossier_txt.lower(), "Expected ventas no verificadas"
        assert "verificación pendiente" in dossier_txt.lower(), "Expected KYC pendiente"
        page.screenshot(path=str(SCREENSHOT_DIR / "15_live_tavily_web_intelligence.png"), full_page=False)

        browser.close()

    summary = {
        "screenshots_captured": sorted([f.name for f in SCREENSHOT_DIR.glob("*.png")]),
        "console_errors": console_errors,
        "page_errors": page_errors,
        "server_5xx": server_5xx,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    if console_errors or page_errors or server_5xx or len(summary["screenshots_captured"]) < 15:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
