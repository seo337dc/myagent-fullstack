"""실제 LLM 어댑터: 키 없이, SDK 응답을 흉내 내서 변환·루프 연결을 확인."""
import json
from types import SimpleNamespace as NS

from app.llm.anthropic_client import AnthropicClient, to_anthropic
from app.llm.base import ToolCall
from app.llm.openai_client import OpenAIClient, to_openai_messages
from tests.conftest import parse_sse

HISTORY = [
    {"role": "system", "content": "규칙"},
    {"role": "user", "content": "날씨"},
    {"role": "assistant", "tool_calls": [ToolCall(id="c1", name="web_search", input={"query": "서울"})]},
    {"role": "tool", "tool_call_id": "c1", "name": "web_search", "content": "맑음", "is_error": False},
]


def test_openai_format():
    out = to_openai_messages(HISTORY)
    assert out[2]["tool_calls"][0]["function"]["name"] == "web_search"
    assert json.loads(out[2]["tool_calls"][0]["function"]["arguments"]) == {"query": "서울"}
    assert out[3] == {"role": "tool", "tool_call_id": "c1", "content": "맑음"}


def test_anthropic_format():
    system, msgs = to_anthropic(HISTORY)
    assert system == "규칙"
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]
    assert msgs[1]["content"][0]["type"] == "tool_use"
    assert msgs[2]["content"][0] == {"type": "tool_result", "tool_use_id": "c1", "content": "맑음", "is_error": False}


def _oa_call(cid, name, args):
    return NS(id=cid, function=NS(name=name, arguments=json.dumps(args, ensure_ascii=False)))


async def test_openai_full_loop(client):
    replies = iter([
        NS(content=None, tool_calls=[_oa_call("c1", "web_search", {"query": "서울 날씨"})]),
        NS(content=None, tool_calls=[_oa_call("c2", "respond", {"blocks": [{"type": "text", "text": "맑아요."}]})]),
    ])
    llm = OpenAIClient(api_key="test", model="test")

    async def fake_create(**kw):
        assert kw["messages"][0]["role"] == "system" and kw["tool_choice"] == "required"
        return NS(choices=[NS(message=next(replies))])

    llm.client = NS(chat=NS(completions=NS(create=fake_create)))
    client.app.state.chat_service.llm = llm
    events = parse_sse((await client.post("/api/chat/stream", json={"text": "날씨 알려줘"})).text)
    names = [n for n, _ in events]
    assert names[:2] == ["tool_start", "tool_result"] and names[-1] == "done"
    assert "".join(d["text"] for n, d in events if n == "text_delta") == "맑아요."


async def test_anthropic_bad_blocks_then_fix(client):
    """respond 형식이 틀리면 LLM에게 되돌려 다시 쓰게 하는지."""
    replies = iter([
        NS(content=[NS(type="tool_use", id="t1", name="respond", input={"blocks": [{"type": "chart"}]})]),
        NS(content=[NS(type="tool_use", id="t2", name="respond", input={"blocks": [{"type": "text", "text": "고쳤어요"}]})]),
    ])
    seen = []

    async def fake_create(**kw):
        seen.append(kw["messages"])
        return next(replies)

    llm = AnthropicClient(api_key="test", model="test")
    llm.client = NS(messages=NS(create=fake_create))
    client.app.state.chat_service.llm = llm
    events = parse_sse((await client.post("/api/chat/stream", json={"text": "안녕"})).text)
    assert events[-1][0] == "done"
    last_turn = seen[1][-1]["content"][0]
    assert last_turn["type"] == "tool_result" and last_turn["is_error"] is True
