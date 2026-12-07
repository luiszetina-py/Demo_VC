"""Server-side configuration and immutable platform invariants for Pay Mex."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = REPO_ROOT / ".env"

# Load root .env strictly on server side without overriding already-set OS env vars unless missing
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH, override=False)


class ImmutableInvariants(BaseModel):
    """Las 10 Reglas No Negociables — invariantes duros imposibles de desactivar."""

    crypto_free_core: bool = True
    no_guaranteed_sales_claims: bool = True
    strict_under_30_days_gate: bool = True
    zero_fabricated_data: bool = True
    authorized_sources_only: bool = True
    strict_epistemic_separation: bool = True
    mandatory_hitl_approvals: bool = True
    transparent_connector_status: bool = True
    prompt_injection_defense: bool = True
    multi_tenant_secret_isolation: bool = True
    live_vs_demo_epistemic_distinction: bool = True


def is_ephemeral_fs_env() -> bool:
    """Detect cloud serverless or read-only root environments that only allow writes in /tmp."""
    return bool(os.getenv("VERCEL") or os.getenv("READONLY_FS"))


def _default_data_dir() -> Path:
    if is_ephemeral_fs_env():
        return Path("/tmp/paymex_data")
    return REPO_ROOT / "backend" / "data"


def _default_db_path() -> Path:
    override = os.getenv("PAYMEX_DB_PATH", "").strip()
    if override:
        p = Path(override)
        if is_ephemeral_fs_env() and not p.is_absolute():
            return Path("/tmp") / p
        return p if p.is_absolute() else REPO_ROOT / p
    return _default_data_dir() / "paymex.db"


def _parse_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "")
    return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]


class Settings(BaseModel):
    app_name: str = "PAY MEX — Living Neural Brain & Swarm Orchestrator"
    slogan: str = "From social signals to products at your door."
    promise: str = (
        "Detectamos demanda emergente. Encontramos proveedores competitivos. "
        "Convertimos tendencias en operaciones comerciales."
    )
    groq_api_key: str = Field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    groq_model: str = Field(
        default_factory=lambda: os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    )
    groq_base_url: str = "https://api.groq.com/openai/v1"
    tavily_api_key: str = Field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))
    tavily_max_calls_per_run: int = Field(
        default_factory=lambda: int(os.getenv("TAVILY_MAX_CALLS_PER_RUN", "12"))
    )
    tavily_cache_ttl_seconds: int = Field(
        default_factory=lambda: int(os.getenv("TAVILY_CACHE_TTL_SECONDS", "1800"))
    )
    tavily_max_results_default: int = Field(
        default_factory=lambda: int(os.getenv("TAVILY_MAX_RESULTS_DEFAULT", "4"))
    )
    tavily_snippet_max_chars: int = Field(
        default_factory=lambda: int(os.getenv("TAVILY_SNIPPET_MAX_CHARS", "650"))
    )
    host: str = Field(default_factory=lambda: os.getenv("PAYMEX_HOST", "0.0.0.0"))
    port: int = Field(default_factory=lambda: int(os.getenv("PORT", os.getenv("PAYMEX_PORT", "8000"))))
    allowed_origins: list[str] = Field(default_factory=_parse_allowed_origins)
    db_path: Path = Field(default_factory=_default_db_path)
    demo_mode: bool = Field(
        default_factory=lambda: os.getenv("PAYMEX_DEMO_MODE", "true").lower() == "true"
    )
    llm_max_concurrency: int = Field(
        default_factory=lambda: int(os.getenv("PAYMEX_LLM_MAX_CONCURRENCY", "4"))
    )
    llm_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("PAYMEX_LLM_TIMEOUT_SECONDS", "45"))
    )
    workspace_dir: Path = Field(default_factory=lambda: _default_data_dir() / "deep_workspace")
    invariants: ImmutableInvariants = Field(default_factory=ImmutableInvariants)
    environment_mode: Literal["LOCAL_DEV", "PRODUCTION"] = "LOCAL_DEV"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    try:
        settings.db_path.parent.mkdir(parents=True, exist_ok=True)
        settings.workspace_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        tmp_dir = Path("/tmp/paymex_data")
        tmp_dir.mkdir(parents=True, exist_ok=True)
        settings.db_path = tmp_dir / settings.db_path.name
        settings.workspace_dir = tmp_dir / "deep_workspace"
        settings.workspace_dir.mkdir(parents=True, exist_ok=True)
    return settings
