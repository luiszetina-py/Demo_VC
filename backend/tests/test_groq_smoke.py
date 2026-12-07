"""Gate 1: Real Live Smoke Tests against Groq Cloud (openai/gpt-oss-120b), LangGraph & Deep Agents."""

from __future__ import annotations

import pytest
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.graph_orchestrator import execute_swarm_run
from app.agents.llm_client import get_groq_manager


class _SmokeStructured(BaseModel):
    provider: str
    model: str
    compliant: bool


@pytest.mark.asyncio
async def test_live_groq_healthcheck_and_structured_output(client):
    # 1. HTTP Healthcheck endpoint
    resp = client.get("/api/health/llm")
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider"] == "groq"
    assert data["model"] == "openai/gpt-oss-120b"
    assert data["status"] == "CONECTADA"
    assert data["model_verified"] is True

    # 2. Direct ChatGroq structured Pydantic output
    mgr = get_groq_manager()
    parsed, meta = await mgr.invoke_structured(
        _SmokeStructured,
        [
            SystemMessage(content="Devuelve provider='groq', model='openai/gpt-oss-120b', compliant=true."),
            HumanMessage(content="Confirma estado."),
        ],
        temperature=0.0,
    )
    assert meta["ok"] is True
    assert meta["model_used"] in mgr.candidate_models()
    assert meta["primary_model"] == "openai/gpt-oss-120b"
    assert parsed is not None
    assert parsed.compliant is True


@pytest.mark.asyncio
async def test_live_deep_agents_and_langgraph_run(isolated_db):
    # 3. Full LangGraph StateGraph run executing PlannerNode (ChatGroq) + Parallel Send() +
    #    LangChain Deep Agents (create_deep_agent + SubAgent + tools) + Verifier + Critic + Generator
    mgr = get_groq_manager()
    run_rec = await execute_swarm_run(
        objective="Evaluar Chaqueta Geo 2026 en México con proveedor Shenzhen Vertex Demo.",
        product_id="prod_chaqueta_geo_2026",
        quantity=300,
        use_llm=True,
        require_hitl=False,
    )
    assert run_rec["status"] == "completed"
    assert run_rec["llm_model"] in mgr.candidate_models()
    assert run_rec.get("primary_model") == "openai/gpt-oss-120b"
    assert len(run_rec["steps"]) >= 6
    assert run_rec["final_report"]["verifier_verdict"]["passed"] is True

    # Verify honest telemetry records model_used
    ticks = [e for e in run_rec["telemetry_events"] if e.get("event_type") == "cost_latency_tick" and e.get("model_used")]
    assert len(ticks) >= 1

    # Verify the Deep Agents sourcing branch executed inside the LangGraph DAG
    sourcing_branches = [
        b
        for b in run_rec["final_report"]["branch_outputs"]
        if b.get("branch") == "sourcing_deep_agents"
    ]
    assert len(sourcing_branches) == 1
    deep_res = sourcing_branches[0]
    assert deep_res["status"] == "completed"
    assert deep_res.get("model_used") in mgr.candidate_models()
    assert "deepagents" in deep_res["engine"].lower() or "deep" in deep_res["engine"].lower()
    assert len(deep_res["synthesis"]) > 15


@pytest.mark.asyncio
async def test_groq_tpd_429_ordered_fallback_sequence(monkeypatch):
    """Verify exact TPD 429 ordered fallback: openai/gpt-oss-120b -> openai/gpt-oss-20b -> llama-3.1-8b-instant."""
    from types import SimpleNamespace
    from app.agents.llm_client import GroqClientManager

    calls_seq: list[str] = []

    class _FakeStructured:
        def __init__(self, model_name: str, fail_models: set[str]):
            self.model_name = model_name
            self.fail_models = fail_models

        async def ainvoke(self, messages):
            calls_seq.append(self.model_name)
            if self.model_name in self.fail_models:
                raise RuntimeError(
                    f"Error code: 429 - Rate limit reached for model `{self.model_name}` on tokens per day (TPD)"
                )
            return {
                "parsed": _SmokeStructured(provider="groq", model=self.model_name, compliant=True),
                "raw": SimpleNamespace(usage_metadata={"total_tokens": 42}),
                "parsing_error": None,
            }

    class _FakeLLM:
        def __init__(self, model_name: str, fail_models: set[str]):
            self.model_name = model_name
            self.fail_models = fail_models
            self.max_retries = 0

        def with_structured_output(self, schema, **kwargs):
            return _FakeStructured(self.model_name, self.fail_models)

    mgr = GroqClientManager()
    assert mgr.candidate_models()[:3] == [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "llama-3.1-8b-instant",
    ]

    # Case 1: 120b hits 429 TPD -> automatic fallback to openai/gpt-oss-20b
    calls_seq.clear()
    monkeypatch.setattr(
        mgr,
        "build_chat_model",
        lambda temperature=0.0, max_tokens=1800, model_id=None: _FakeLLM(
            model_id or mgr.model_id, {"openai/gpt-oss-120b"}
        ),
    )
    parsed1, meta1 = await mgr.invoke_structured(_SmokeStructured, [HumanMessage(content="probe")])
    assert parsed1 is not None and parsed1.model == "openai/gpt-oss-20b"
    assert meta1["ok"] is True
    assert meta1["model_used"] == "openai/gpt-oss-20b"
    assert meta1["fallback_used"] is True
    assert meta1["status"] == "FALLBACK_ACTIVO"
    assert calls_seq == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]

    # Case 2: 120b AND 20b hit 429 TPD -> automatic ordered fallback to llama-3.1-8b-instant
    calls_seq.clear()
    monkeypatch.setattr(
        mgr,
        "build_chat_model",
        lambda temperature=0.0, max_tokens=1800, model_id=None: _FakeLLM(
            model_id or mgr.model_id, {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}
        ),
    )
    parsed2, meta2 = await mgr.invoke_structured(_SmokeStructured, [HumanMessage(content="probe")])
    assert parsed2 is not None and parsed2.model == "llama-3.1-8b-instant"
    assert meta2["ok"] is True
    assert meta2["model_used"] == "llama-3.1-8b-instant"
    assert meta2["fallback_used"] is True
    assert meta2["attempted_models"] == [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "llama-3.1-8b-instant",
    ]
