"""Groq Cloud ChatGroq (openai/gpt-oss-120b) Client with Concurrency Semaphore, Backoff, Structured Output & Healthcheck."""

from __future__ import annotations

import asyncio
import random
import time
from datetime import datetime, timezone
from typing import Any, Optional, Type, TypeVar

import httpx
from langchain_core.messages import BaseMessage
from langchain_groq import ChatGroq
from pydantic import BaseModel

from app.config import get_settings
from app.schemas.api import LLMHealthResponse

TModel = TypeVar("TModel", bound=BaseModel)


DEFAULT_FALLBACK_MODELS: tuple[str, ...] = (
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
    "qwen/qwen3.8-27b",
)


def is_tpd_exhausted_error(exc: Exception) -> bool:
    """Detect Groq 429 daily token exhaustion (TPD) or multi-minute wait requiring immediate fallback."""
    import re

    msg_low = str(exc).lower()
    if "tokens per day" in msg_low or "(tpd)" in msg_low or "daily" in msg_low:
        return True
    if "429" in msg_low or "rate" in msg_low:
        m_wait = re.search(r"try again in\s+(\d+(?:\.\d+)?)s", msg_low)
        if m_wait and float(m_wait.group(1)) > 15.0:
            return True
    return False


def is_model_unavailable_error(exc: Exception) -> bool:
    """Detect 404 model_not_found or unsupported model access on secondary fallback candidates."""
    msg_low = str(exc).lower()
    return "model_not_found" in msg_low or "does not exist" in msg_low or "404" in msg_low


class GroqClientManager:
    def __init__(self) -> None:
        settings = get_settings()
        self.model_id = settings.groq_model
        self.fallback_models: list[str] = [
            m for m in DEFAULT_FALLBACK_MODELS if m != self.model_id
        ]
        self.timeout_s = settings.llm_timeout_seconds
        self._max_concurrency = max(1, settings.llm_max_concurrency)
        self._semaphores: dict[int, asyncio.Semaphore] = {}
        self.last_rate_limited: bool = False
        self.last_model_used: str = self.model_id
        self.fallback_events: int = 0
        self.last_error: Optional[str] = None
        self.total_tokens_used: int = 0
        self.total_calls: int = 0

    def candidate_models(self) -> list[str]:
        """Return ordered models starting with primary openai/gpt-oss-120b followed by TPD fallbacks."""
        ordered = [self.model_id]
        for m in self.fallback_models:
            if m not in ordered:
                ordered.append(m)
        return ordered

    def get_semaphore(self) -> asyncio.Semaphore:
        loop_id = id(asyncio.get_running_loop())
        sem = self._semaphores.get(loop_id)
        if sem is None:
            sem = asyncio.Semaphore(self._max_concurrency)
            self._semaphores[loop_id] = sem
        return sem

    def build_chat_model(
        self,
        temperature: float = 0.0,
        max_tokens: int = 1800,
        model_id: Optional[str] = None,
    ) -> ChatGroq:
        settings = get_settings()
        if not settings.groq_api_key:
            raise RuntimeError(
                "GROQ_API_KEY no configurada en entorno del servidor (.env)."
            )
        target_model = model_id or self.model_id
        return ChatGroq(
            api_key=settings.groq_api_key,  # type: ignore[arg-type]
            model=target_model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=self.timeout_s,
            max_retries=1,
        )

    async def healthcheck(self) -> LLMHealthResponse:
        settings = get_settings()
        now_iso = datetime.now(timezone.utc).isoformat()
        if not settings.groq_api_key:
            return LLMHealthResponse(
                provider="groq",
                model=self.model_id,
                status="ERROR",
                model_verified=False,
                latency_ms=0.0,
                detail="GROQ_API_KEY ausente en configuración del servidor.",
                checked_at=now_iso,
            )

        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.get(
                    f"{settings.groq_base_url}/models",
                    headers={
                        "Authorization": f"Bearer {settings.groq_api_key}",
                        "User-Agent": "paymex-healthcheck/1.0",
                    },
                )
            lat = round((time.perf_counter() - t0) * 1000.0, 2)
            if resp.status_code == 429:
                self.last_rate_limited = True
                return LLMHealthResponse(
                    provider="groq",
                    model=self.model_id,
                    status="DEGRADADO / RATE LIMITED",
                    model_verified=False,
                    latency_ms=lat,
                    detail="HTTP 429 de Groq API; operando en modo degradado con fallback.",
                    checked_at=now_iso,
                )
            if resp.status_code != 200:
                self.last_error = f"HTTP {resp.status_code}"
                return LLMHealthResponse(
                    provider="groq",
                    model=self.model_id,
                    status="ERROR",
                    model_verified=False,
                    latency_ms=lat,
                    detail=f"Groq /models devolvió HTTP {resp.status_code}",
                    checked_at=now_iso,
                )

            models = [m.get("id") for m in resp.json().get("data", [])]
            has_target = self.model_id in models
            active_fallbacks = [m for m in self.fallback_models if m in models]
            self.last_rate_limited = False
            self.last_error = None
            return LLMHealthResponse(
                provider="groq",
                model=self.model_id,
                status="CONECTADA" if has_target else "ERROR",
                model_verified=has_target,
                latency_ms=lat,
                detail=(
                    f"Groq conectado · {self.model_id} verificado entre {len(models)} modelos activos"
                    + (
                        f" (fallback TPD listo: {', '.join(active_fallbacks)})."
                        if active_fallbacks
                        else "."
                    )
                    if has_target
                    else f"Modelo {self.model_id} no aparece en /openai/v1/models."
                ),
                checked_at=now_iso,
            )
        except Exception as exc:
            lat = round((time.perf_counter() - t0) * 1000.0, 2)
            self.last_error = repr(exc)
            return LLMHealthResponse(
                provider="groq",
                model=self.model_id,
                status="ERROR",
                model_verified=False,
                latency_ms=lat,
                detail=f"Fallo de conexión a Groq API: {type(exc).__name__}",
                checked_at=now_iso,
            )

    async def invoke_structured(
        self,
        schema: Type[TModel],
        messages: list[BaseMessage] | str,
        temperature: float = 0.0,
        max_attempts: int = 3,
    ) -> tuple[Optional[TModel], dict[str, Any]]:
        """
        Structured output call starting on primary ChatGroq (`openai/gpt-oss-120b`) with:
          - Concurrency semaphore per event loop
          - Short TPM backoff (<=15s) + immediate ordered TPD fallback
            (`openai/gpt-oss-20b` -> `llama-3.1-8b-instant`) when 429 TPD occurs
          - Honest reporting of `meta["model_used"]` and `meta["fallback_used"]`
        """
        import re

        candidates = self.candidate_models()
        attempted_models: list[str] = []
        last_exc: Optional[Exception] = None

        async with self.get_semaphore():
            for idx, candidate in enumerate(candidates):
                attempted_models.append(candidate)
                llm = self.build_chat_model(
                    temperature=temperature,
                    max_tokens=350,
                    model_id=candidate,
                )
                llm.max_retries = 0
                structured = llm.with_structured_output(
                    schema, method="json_schema", strict=True, include_raw=True
                )

                should_fallback = False
                for attempt in range(1, max_attempts + 1):
                    t0 = time.perf_counter()
                    try:
                        res = await structured.ainvoke(messages)
                        lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                        raw_msg = res.get("raw") if isinstance(res, dict) else None
                        parsed = res.get("parsed") if isinstance(res, dict) else res
                        parsing_err = (
                            res.get("parsing_error") if isinstance(res, dict) else None
                        )

                        tokens = 0
                        if raw_msg is not None:
                            meta = getattr(raw_msg, "usage_metadata", None) or {}
                            tokens = int(meta.get("total_tokens", 0))
                        self.total_tokens_used += tokens
                        self.total_calls += 1

                        if parsed is not None and parsing_err is None:
                            self.last_rate_limited = False
                            self.last_model_used = candidate
                            is_fallback = candidate != self.model_id
                            if is_fallback:
                                self.fallback_events += 1
                            return parsed, {
                                "ok": True,
                                "latency_ms": lat_ms,
                                "tokens": tokens,
                                "attempt": attempt,
                                "status": "FALLBACK_ACTIVO" if is_fallback else "CONECTADA",
                                "model_used": candidate,
                                "primary_model": self.model_id,
                                "fallback_used": is_fallback,
                                "attempted_models": attempted_models,
                            }
                        last_exc = ValueError(f"Parsing error: {parsing_err}")
                    except Exception as exc:
                        last_exc = exc
                        msg_low = str(exc).lower()
                        is_rate_or_transient = (
                            "429" in msg_low
                            or "rate" in msg_low
                            or "503" in msg_low
                            or "timeout" in msg_low
                        )
                        if is_rate_or_transient:
                            self.last_rate_limited = True
                        if is_tpd_exhausted_error(exc) or (
                            idx > 0 and is_model_unavailable_error(exc)
                        ):
                            should_fallback = True
                            break
                        if attempt < max_attempts and is_rate_or_transient:
                            m_wait = re.search(
                                r"try again in\s+(\d+(?:\.\d+)?)s", msg_low
                            )
                            if m_wait:
                                suggested = float(m_wait.group(1))
                                if suggested > 15.0:
                                    should_fallback = True
                                    break
                                backoff = min(
                                    15.0, suggested + random.uniform(0.4, 0.9)
                                )
                            else:
                                backoff = (1.5 * (2 ** (attempt - 1))) + random.uniform(
                                    0.2, 0.5
                                )
                            await asyncio.sleep(backoff)
                        elif attempt >= max_attempts and is_rate_or_transient:
                            should_fallback = True
                            break

                if not should_fallback and last_exc is not None:
                    # Non-rate error on primary shouldn't silently swap unless transient rate limit or TPD
                    msg_low = str(last_exc).lower()
                    if not (
                        is_tpd_exhausted_error(last_exc)
                        or "429" in msg_low
                        or "rate" in msg_low
                    ):
                        break

        status_str = "DEGRADADO / RATE LIMITED" if self.last_rate_limited else "ERROR"
        return None, {
            "ok": False,
            "latency_ms": 0.0,
            "tokens": 0,
            "attempt": max_attempts,
            "status": status_str,
            "model_used": None,
            "primary_model": self.model_id,
            "fallback_used": len(attempted_models) > 1,
            "attempted_models": attempted_models,
            "error": repr(last_exc),
        }


_groq_manager: Optional[GroqClientManager] = None


def get_groq_manager() -> GroqClientManager:
    global _groq_manager
    if _groq_manager is None:
        _groq_manager = GroqClientManager()
    return _groq_manager
