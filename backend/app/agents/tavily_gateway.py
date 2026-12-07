"""Centralized PayMexTavilyGateway — Real-Time Web Intelligence with TPM Guard, TTL Cache & Epistemic Hygiene."""

from __future__ import annotations

import asyncio
import hashlib
import json
import random
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Literal, Optional
from urllib.parse import urlparse

from tavily import AsyncTavilyClient

from app.config import get_settings
from app.db.database import get_db
from app.schemas.entities import AgentEvidence, EpistemicLabel
from app.security.audit_ledger import append_audit_event
from app.security.prompt_defense import (
    sanitize_external_text,
    sanitize_html_xss,
    wrap_external_evidence,
)


class PayMexTavilyGateway:
    """
    Single governed entrypoint for Tavily Search API across all 33 agents and Deep Subagents.
    Enforces:
      - max_results <= 4, include_raw_content = False, snippet <= 650 chars (Groq TPM protection)
      - Anti-prompt-injection & XSS sanitization + <untrusted_external_evidence> isolation
      - Epistemic tagging: epistemic_status='HECHO OBSERVADO', source_connector='TAVILY_SEARCH_API'
      - 1800s SQLite + memory TTL cache
      - Per-run budget cap (TAVILY_MAX_CALLS_PER_RUN=12)
      - Event-loop-aware semaphore & exponential backoff with jitter on 429/5xx
    """

    def __init__(self) -> None:
        self._mem_cache: dict[str, tuple[float, list[dict[str, Any]]]] = {}
        self._run_call_counts: dict[str, int] = {}
        self._semaphores: dict[int, asyncio.Semaphore] = {}
        self.total_live_calls: int = 0
        self.total_cache_hits: int = 0
        self.last_status: str = "PENDIENTE"
        self.last_latency_ms: float = 0.0
        self.last_error: Optional[str] = None

    def _get_semaphore(self) -> asyncio.Semaphore:
        loop_id = id(asyncio.get_running_loop())
        sem = self._semaphores.get(loop_id)
        if sem is None:
            sem = asyncio.Semaphore(4)
            self._semaphores[loop_id] = sem
        return sem

    def _make_cache_key(
        self,
        query: str,
        topic: str,
        search_depth: str,
        max_results: int,
        include_domains: list[str],
    ) -> str:
        norm_q = " ".join(query.strip().lower().split())
        raw = json.dumps(
            [norm_q, topic, search_depth, max_results, sorted(include_domains)],
            ensure_ascii=False,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _read_cache(self, cache_key: str) -> Optional[list[dict[str, Any]]]:
        now_ts = time.time()
        entry = self._mem_cache.get(cache_key)
        if entry and entry[0] > now_ts:
            return entry[1]
        try:
            row = get_db().fetch_one(
                "SELECT expires_at, payload_json FROM tavily_cache WHERE cache_key = ?",
                (cache_key,),
            )
            if row and float(row["expires_at"]) > now_ts:
                data = json.loads(row["payload_json"])
                self._mem_cache[cache_key] = (float(row["expires_at"]), data)
                return data
        except Exception:
            pass
        return None

    def _write_cache(self, cache_key: str, records: list[dict[str, Any]]) -> None:
        ttl = get_settings().tavily_cache_ttl_seconds
        exp = time.time() + ttl
        self._mem_cache[cache_key] = (exp, records)
        try:
            get_db().execute(
                """
                INSERT INTO tavily_cache (cache_key, expires_at, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET expires_at=excluded.expires_at, payload_json=excluded.payload_json
                """,
                (cache_key, exp, json.dumps(records, default=str, ensure_ascii=False)),
            )
        except Exception:
            pass

    @staticmethod
    def sanitize_and_normalize_hit(
        raw_hit: dict[str, Any],
        *,
        run_id: str,
        agent_id: str,
        query_used: str,
        cache_hit: bool,
        snippet_max_chars: int = 650,
    ) -> AgentEvidence:
        """Normalize one raw Tavily hit into an epistemic HECHO OBSERVADO AgentEvidence record."""
        raw_url = str(raw_hit.get("url") or "").strip()
        parsed_domain = urlparse(raw_url).netloc.lower() if raw_url else "fuente-externa"
        raw_title = str(raw_hit.get("title") or "Sin título").strip()
        raw_content = str(raw_hit.get("content") or raw_hit.get("snippet") or "").strip()
        raw_pub = str(raw_hit.get("published_date") or "").strip() or "sin fecha declarada"
        score = raw_hit.get("score")

        san_title = sanitize_external_text(raw_title, source=f"tavily_title:{parsed_domain}")
        san_body = sanitize_external_text(raw_content, source=f"tavily_body:{parsed_domain}")
        injection_detected = san_title.injection_detected or san_body.injection_detected

        clean_title = sanitize_html_xss(san_title.sanitized_text)[:180]
        clean_snippet = san_body.sanitized_text[:snippet_max_chars]
        if len(san_body.sanitized_text) > snippet_max_chars:
            clean_snippet = clean_snippet[: snippet_max_chars - 1].rstrip() + "…"

        now = datetime.now(timezone.utc)
        return AgentEvidence(
            id=f"ev_tvly_{uuid.uuid4().hex[:10]}",
            run_id=run_id,
            agent_id=agent_id,
            claim=f"{clean_title}: {clean_snippet}"[:snippet_max_chars],
            epistemic_label=EpistemicLabel.HECHO_OBSERVADO,
            epistemic_status="HECHO OBSERVADO",
            source_connector="TAVILY_SEARCH_API",
            source_ref=raw_url or parsed_domain,
            url=raw_url or None,
            domain=parsed_domain,
            title=clean_title,
            snippet=clean_snippet,
            published_date=raw_pub,
            retrieved_at=now,
            relevance_score=round(float(score), 4) if score is not None else None,
            query_used=query_used,
            cache_hit=cache_hit,
            injection_detected=injection_detected,
            mode="live",
            verified_by_deterministic_check=True,
            created_at=now,
        )

    def format_evidence_for_llm(self, evidences: list[AgentEvidence]) -> str:
        """Wrap Tavily results inside <untrusted_external_evidence> boundaries for Groq context."""
        blocks = []
        for ev in evidences:
            blocks.append(
                wrap_external_evidence(
                    f"[{ev.domain} | {ev.published_date}] {ev.title}\n{ev.snippet or ev.claim}",
                    source=f"TAVILY:{ev.domain}",
                    url=ev.url or "",
                )
            )
        return "\n".join(blocks)

    def get_run_calls_used(self, run_id: str) -> int:
        return self._run_call_counts.get(run_id, 0)

    async def search(
        self,
        query: str,
        *,
        run_id: str = "run_adhoc",
        agent_id: str = "AG-01",
        topic: Literal["general", "news", "finance"] = "general",
        search_depth: Literal["basic", "advanced"] = "basic",
        max_results: Optional[int] = None,
        include_domains: Optional[list[str]] = None,
        bypass_cache: bool = False,
    ) -> dict[str, Any]:
        """Execute a governed Tavily search enforcing cap, cache, sanitization, and TPM truncation."""
        settings = get_settings()
        safe_q = sanitize_external_text(query, source="tavily_query").sanitized_text
        capped_results = min(
            max(1, int(max_results or settings.tavily_max_results_default)),
            4,
        )
        domains = list(include_domains or [])
        snippet_cap = min(650, settings.tavily_snippet_max_chars)
        cache_key = self._make_cache_key(safe_q, topic, search_depth, capped_results, domains)

        # 1. Check TTL Cache first (cache hits do not burn API budget)
        if not bypass_cache:
            cached = self._read_cache(cache_key)
            if cached is not None:
                self.total_cache_hits += 1
                evidences = [
                    self.sanitize_and_normalize_hit(
                        hit,
                        run_id=run_id,
                        agent_id=agent_id,
                        query_used=safe_q,
                        cache_hit=True,
                        snippet_max_chars=snippet_cap,
                    )
                    for hit in cached[:capped_results]
                ]
                return {
                    "ok": True,
                    "status": "CONECTADA",
                    "cache_hit": True,
                    "query": safe_q,
                    "calls_used_in_run": self.get_run_calls_used(run_id),
                    "max_calls_per_run": settings.tavily_max_calls_per_run,
                    "evidences": evidences,
                    "llm_context_block": self.format_evidence_for_llm(evidences),
                }

        # 2. Enforce strict per-run call cap
        used = self._run_call_counts.get(run_id, 0)
        if used >= settings.tavily_max_calls_per_run:
            return {
                "ok": False,
                "status": "BUDGET_CAP_REACHED",
                "cache_hit": False,
                "query": safe_q,
                "calls_used_in_run": used,
                "max_calls_per_run": settings.tavily_max_calls_per_run,
                "error": f"Límite TAVILY_MAX_CALLS_PER_RUN ({settings.tavily_max_calls_per_run}) alcanzado en {run_id}.",
                "evidences": [],
                "llm_context_block": "",
            }

        if not settings.tavily_api_key:
            self.last_status = "ERROR"
            self.last_error = "TAVILY_API_KEY ausente en entorno del servidor."
            return {
                "ok": False,
                "status": "ERROR",
                "cache_hit": False,
                "query": safe_q,
                "error": self.last_error,
                "evidences": [],
                "llm_context_block": "",
            }

        # 3. Execute live Tavily Search with semaphore & exponential backoff
        last_exc: Optional[Exception] = None
        async with self._get_semaphore():
            for attempt in range(1, 4):
                t0 = time.perf_counter()
                try:
                    client = AsyncTavilyClient(api_key=settings.tavily_api_key)
                    kwargs: dict[str, Any] = {
                        "query": safe_q,
                        "topic": topic,
                        "search_depth": search_depth,
                        "max_results": capped_results,
                        "include_raw_content": False,
                        "include_answer": False,
                    }
                    if domains:
                        kwargs["include_domains"] = domains
                    resp = await asyncio.wait_for(client.search(**kwargs), timeout=15.0)
                    lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    raw_results = list(resp.get("results", []))[:capped_results]

                    self._run_call_counts[run_id] = used + 1
                    self.total_live_calls += 1
                    self.last_status = "CONECTADA"
                    self.last_latency_ms = lat_ms
                    self.last_error = None

                    # Persist cache with normalized base fields
                    cache_payload = [
                        {
                            "url": r.get("url"),
                            "title": r.get("title"),
                            "content": r.get("content"),
                            "published_date": r.get("published_date"),
                            "score": r.get("score"),
                        }
                        for r in raw_results
                    ]
                    self._write_cache(cache_key, cache_payload)

                    evidences = [
                        self.sanitize_and_normalize_hit(
                            hit,
                            run_id=run_id,
                            agent_id=agent_id,
                            query_used=safe_q,
                            cache_hit=False,
                            snippet_max_chars=snippet_cap,
                        )
                        for hit in cache_payload
                    ]
                    append_audit_event(
                        actor=f"{agent_id}/Tavily",
                        event_type="tavily_live_search",
                        payload_summary=f"Consulta Tavily '{safe_q[:60]}' -> {len(evidences)} fuentes (HECHO OBSERVADO)",
                        payload_json={
                            "run_id": run_id,
                            "query": safe_q,
                            "urls": [e.url for e in evidences],
                            "latency_ms": lat_ms,
                        },
                    )
                    return {
                        "ok": True,
                        "status": "CONECTADA",
                        "cache_hit": False,
                        "latency_ms": lat_ms,
                        "query": safe_q,
                        "calls_used_in_run": self._run_call_counts[run_id],
                        "max_calls_per_run": settings.tavily_max_calls_per_run,
                        "evidences": evidences,
                        "llm_context_block": self.format_evidence_for_llm(evidences),
                    }
                except Exception as exc:
                    last_exc = exc
                    msg_low = str(exc).lower()
                    is_rl = "429" in msg_low or "rate" in msg_low
                    is_transient = is_rl or "50" in msg_low or "timeout" in msg_low
                    self.last_status = "RATE LIMITED" if is_rl else "ERROR"
                    self.last_error = type(exc).__name__
                    if is_transient and attempt < 3:
                        await asyncio.sleep((1.2 * (2 ** (attempt - 1))) + random.uniform(0.1, 0.4))
                        continue
                    break

        return {
            "ok": False,
            "status": self.last_status,
            "cache_hit": False,
            "query": safe_q,
            "calls_used_in_run": self.get_run_calls_used(run_id),
            "max_calls_per_run": settings.tavily_max_calls_per_run,
            "error": f"Tavily error: {repr(last_exc)}",
            "evidences": [],
            "llm_context_block": "",
        }

    async def healthcheck(self) -> dict[str, Any]:
        """Verify live Tavily API connectivity and report metrics."""
        settings = get_settings()
        now_iso = datetime.now(timezone.utc).isoformat()
        if not settings.tavily_api_key:
            return {
                "connector": "TAVILY_SEARCH_API",
                "status": "ERROR",
                "latency_ms": 0.0,
                "calls_total": self.total_live_calls,
                "cache_hits": self.total_cache_hits,
                "detail": "TAVILY_API_KEY ausente en .env del servidor.",
                "checked_at": now_iso,
            }

        t0 = time.perf_counter()
        try:
            client = AsyncTavilyClient(api_key=settings.tavily_api_key)
            resp = await asyncio.wait_for(
                client.search(
                    query="comercio exterior mexico tendencia producto",
                    max_results=1,
                    search_depth="basic",
                    include_raw_content=False,
                    include_answer=False,
                ),
                timeout=12.0,
            )
            lat = round((time.perf_counter() - t0) * 1000.0, 2)
            results_len = len(resp.get("results", []))
            self.last_status = "CONECTADA"
            self.last_latency_ms = lat
            self.last_error = None
            return {
                "connector": "TAVILY_SEARCH_API",
                "status": "CONECTADA",
                "latency_ms": lat,
                "calls_total": self.total_live_calls,
                "cache_hits": self.total_cache_hits,
                "detail": f"Tavily Search API operativa ({results_len} hit de verificación · max_results<=4, snippet<=650c).",
                "checked_at": now_iso,
            }
        except Exception as exc:
            lat = round((time.perf_counter() - t0) * 1000.0, 2)
            is_rl = "429" in str(exc) or "rate" in str(exc).lower()
            st = "RATE LIMITED" if is_rl else "ERROR"
            self.last_status = st
            self.last_error = type(exc).__name__
            return {
                "connector": "TAVILY_SEARCH_API",
                "status": st,
                "latency_ms": lat,
                "calls_total": self.total_live_calls,
                "cache_hits": self.total_cache_hits,
                "detail": f"Error verificando Tavily: {type(exc).__name__}",
                "checked_at": now_iso,
            }


_tavily_gateway: Optional[PayMexTavilyGateway] = None


def get_tavily_gateway() -> PayMexTavilyGateway:
    global _tavily_gateway
    if _tavily_gateway is None:
        _tavily_gateway = PayMexTavilyGateway()
    return _tavily_gateway
