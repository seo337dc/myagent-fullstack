"""Anthropic Messages API 어댑터. system은 별도 인자, 도구 결과는 user 메시지 안의 tool_result 블록."""
from anthropic import APIError, AsyncAnthropic

from app.llm.base import ChatMessage, LLMError, LLMResponse, ToolCall, ToolSpec


def to_anthropic(messages: list[ChatMessage]) -> tuple[str, list[dict]]:
    system = "\n\n".join(m.get("content", "") for m in messages if m["role"] == "system")
    out: list[dict] = []

    def push(role: str, block: dict) -> None:
        # Anthropic은 같은 role이 연속되면 안 됨 → 앞 메시지에 블록을 이어 붙인다
        if out and out[-1]["role"] == role:
            out[-1]["content"].append(block)
        else:
            out.append({"role": role, "content": [block]})

    for m in messages:
        role = m["role"]
        if role == "system":
            continue
        if role == "assistant" and m.get("tool_calls"):
            if m.get("content"):
                push("assistant", {"type": "text", "text": m["content"]})
            for c in m["tool_calls"]:
                push("assistant", {"type": "tool_use", "id": c.id, "name": c.name, "input": c.input})
        elif role == "tool":
            push("user", {"type": "tool_result", "tool_use_id": m["tool_call_id"],
                          "content": m.get("content", ""), "is_error": bool(m.get("is_error"))})
        else:
            push(role, {"type": "text", "text": m.get("content", "") or " "})
    return system, out


def to_anthropic_tools(tools: list[ToolSpec]) -> list[dict]:
    return [{"name": t["name"], "description": t["description"], "input_schema": t["input_schema"]} for t in tools]


def from_anthropic(res) -> LLMResponse:
    calls, texts = [], []
    for b in res.content:
        if b.type == "tool_use":
            calls.append(ToolCall(id=b.id, name=b.name, input=dict(b.input or {})))
        elif b.type == "text":
            texts.append(b.text)
    return LLMResponse(tool_calls=calls, text="\n".join(texts) or None)


class AnthropicClient:
    def __init__(self, api_key: str, model: str):
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def complete(self, messages: list[ChatMessage], tools: list[ToolSpec]) -> LLMResponse:
        system, msgs = to_anthropic(messages)
        try:
            res = await self.client.messages.create(
                model=self.model, max_tokens=2048, system=system, messages=msgs,
                tools=to_anthropic_tools(tools), tool_choice={"type": "any"},
            )
        except APIError as e:
            raise LLMError("LLM_UNAVAILABLE", f"AI 응답을 받지 못했어요. ({type(e).__name__})") from e
        return from_anthropic(res)
