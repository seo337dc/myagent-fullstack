"""Gemini·Ollama(OpenAI 호환) 연결: 키 없이 설정 → 어댑터 선택, 차원 맞추기, tool_choice 폴백 확인."""
import math
from types import SimpleNamespace as NS

import httpx
import pytest
from openai import BadRequestError

from app.config import Settings
from app.llm.factory import build_llm
from app.llm.fake import FakeLLM
from app.llm.openai_client import OpenAIClient
from app.memory.embedder import DIM, FakeEmbedder, OpenAIEmbedder, build_embedder, fit_dim

BASE = dict(openai_api_key=None, gemini_api_key=None, anthropic_api_key=None, _env_file=None)


def test_gemini_llm_uses_compat_base_url():
    llm = build_llm(Settings(**{**BASE, "llm_provider": "gemini", "gemini_api_key": "k"}))
    assert isinstance(llm, OpenAIClient)
    assert "generativelanguage.googleapis.com" in str(llm.client.base_url)
    assert llm.tool_choice == "required"


def test_gemini_without_key_falls_back_to_fake():
    assert isinstance(build_llm(Settings(**{**BASE, "llm_provider": "gemini"})), FakeLLM)


def test_ollama_llm_needs_no_key():
    llm = build_llm(Settings(**{**BASE, "llm_provider": "ollama"}))
    assert isinstance(llm, OpenAIClient)
    assert "11434" in str(llm.client.base_url) and llm.tool_choice == "auto"


def test_embedder_auto_order():
    assert isinstance(build_embedder(Settings(**BASE)), FakeEmbedder)
    g = build_embedder(Settings(**{**BASE, "gemini_api_key": "k"}))
    assert isinstance(g, OpenAIEmbedder) and g.send_dimensions is False
    o = build_embedder(Settings(**{**BASE, "openai_api_key": "k", "gemini_api_key": "k"}))
    assert o.send_dimensions is True  # OpenAI 키가 우선
    ol = build_embedder(Settings(**{**BASE, "embedding_provider": "ollama"}))
    assert "11434" in str(ol.client.base_url)


def test_fit_dim_pad_and_truncate_keep_cosine():
    a, b = [1.0, 2.0, 0.0], [2.0, 1.0, 1.0]
    pa, pb = fit_dim(a), fit_dim(b)
    assert len(pa) == DIM
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    want = sum(x * y for x, y in zip(a, b)) / (na * nb)
    assert abs(sum(x * y for x, y in zip(pa, pb)) - want) < 1e-9  # 0 채움은 코사인 불변
    long = fit_dim([1.0] * 3072)
    assert len(long) == DIM and abs(sum(x * x for x in long) - 1) < 1e-9


async def test_embedder_no_dimensions_param_for_compat():
    e = OpenAIEmbedder("k", "gemini-embedding-001", base_url="https://example.invalid/", send_dimensions=False)
    seen = {}

    async def create(**kw):
        seen.update(kw)
        return NS(data=[NS(embedding=[0.5] * 3072)])

    e.client = NS(embeddings=NS(create=create))
    out = await e.embed(["안녕"])
    assert "dimensions" not in seen and len(out[0]) == DIM


async def test_tool_choice_required_rejected_then_auto():
    llm = OpenAIClient("k", "m", base_url="https://example.invalid/")
    calls = []

    async def create(**kw):
        calls.append(kw["tool_choice"])
        if kw["tool_choice"] == "required":
            req = httpx.Request("POST", "https://example.invalid/chat/completions")
            raise BadRequestError("bad", response=httpx.Response(400, request=req), body=None)
        return NS(choices=[NS(message=NS(content="안녕하세요", tool_calls=None))])

    llm.client = NS(chat=NS(completions=NS(create=create)))
    r = await llm.complete([{"role": "user", "content": "hi"}], [])
    assert calls == ["required", "auto"] and r.text == "안녕하세요"
    await llm.complete([{"role": "user", "content": "hi"}], [])
    assert calls[-1] == "auto"  # 이후에도 auto 유지


def test_flatten_schema_inlines_nested_refs():
    from app.agent.respond import RESPOND_SPEC
    from app.llm.openai_client import to_openai_tools

    params = to_openai_tools([RESPOND_SPEC])[0]["function"]["parameters"]
    text = str(params)
    assert "$ref" not in text and "$defs" not in text and "discriminator" not in text and "const" not in text
    variants = params["properties"]["blocks"]["items"]["anyOf"]
    links = next(v for v in variants if v["properties"]["type"]["enum"] == ["links"])
    assert links["properties"]["items"]["items"]["required"] == ["url", "label"]  # LinkItem 펼쳐짐


def test_gemini_thought_signature_round_trip():
    """Gemini 3는 도구 호출에 thought_signature를 붙여 주고, 다음 요청에 그대로 돌려받아야 한다."""
    from app.llm.openai_client import from_openai_message, to_openai_messages
    from app.schemas.approvals import dump_context, load_context

    sig = {"google": {"thought_signature": "abc"}}
    call = NS(id="c1", extra_content=sig, function=NS(name="memory_search", arguments='{"query":"커피"}'))
    tc = from_openai_message(NS(content=None, tool_calls=[call])).tool_calls[0]
    assert tc.extra == {"extra_content": sig}
    msgs = [{"role": "assistant", "tool_calls": [tc]}]
    assert to_openai_messages(msgs)[0]["tool_calls"][0]["extra_content"] == sig
    # 승인 대기(F6)로 DB에 저장했다 꺼내도 유지
    assert load_context(dump_context(msgs))[0]["tool_calls"][0].extra == {"extra_content": sig}
