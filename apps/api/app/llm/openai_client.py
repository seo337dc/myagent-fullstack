"""OpenAI Chat Completions 어댑터. 우리 공통 형식(ChatMessage/ToolSpec) ↔ OpenAI 형식 변환."""
import json

from openai import APIError, AsyncOpenAI, BadRequestError

from app.llm.schema import flatten_schema
from app.llm.base import ChatMessage, LLMError, LLMResponse, ToolCall, ToolSpec


def to_openai_messages(messages: list[ChatMessage]) -> list[dict]:
    out: list[dict] = []
    for m in messages:
        role = m["role"]
        if role == "assistant" and m.get("tool_calls"):
            out.append({
                "role": "assistant",
                "content": m.get("content"),
                "tool_calls": [
                    {"id": c.id, "type": "function",
                     "function": {"name": c.name, "arguments": json.dumps(c.input, ensure_ascii=False)},
                     **(c.extra or {})}  # Gemini thought_signature(extra_content) 되돌려 보내기
                    for c in m["tool_calls"]
                ],
            })
        elif role == "tool":
            content = m.get("content", "")
            out.append({"role": "tool", "tool_call_id": m["tool_call_id"],
                        "content": f"[오류] {content}" if m.get("is_error") else content})
        else:
            out.append({"role": role, "content": m.get("content", "")})
    return out


def to_openai_tools(tools: list[ToolSpec]) -> list[dict]:
    return [{"type": "function", "function": {
        "name": t["name"], "description": t["description"], "parameters": flatten_schema(t["input_schema"])}} for t in tools]


def from_openai_message(msg) -> LLMResponse:
    calls = []
    for c in msg.tool_calls or []:
        try:
            args = json.loads(c.function.arguments or "{}")
        except json.JSONDecodeError:
            args = {}
        extra_content = getattr(c, "extra_content", None)
        if extra_content is None and hasattr(c, "model_extra"):
            extra_content = (c.model_extra or {}).get("extra_content")
        calls.append(ToolCall(id=c.id, name=c.function.name, input=args,
                              extra={"extra_content": extra_content} if extra_content else None))
    return LLMResponse(tool_calls=calls, text=msg.content)


class OpenAIClient:
    """OpenAI와 OpenAI 호환 서버(Gemini, Ollama)에 같이 쓰는 어댑터."""

    def __init__(self, api_key: str, model: str, base_url: str | None = None,
                 tool_choice: str = "required"):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url or None)
        self.model = model
        self.base_url = base_url
        # required = 항상 도구(최종은 respond)로 답하게. 서버가 거절하면 auto로 한 번 내려간다.
        self.tool_choice = tool_choice

    async def _create(self, messages: list[ChatMessage], tools: list[ToolSpec]):
        return await self.client.chat.completions.create(
            model=self.model,
            messages=to_openai_messages(messages),
            tools=to_openai_tools(tools),
            tool_choice=self.tool_choice,
        )

    async def complete(self, messages: list[ChatMessage], tools: list[ToolSpec]) -> LLMResponse:
        try:
            try:
                res = await self._create(messages, tools)
            except BadRequestError:
                if self.tool_choice != "required":
                    raise
                # 일부 호환 서버는 tool_choice=required를 모름 → auto로 바꿔 다시 (이후에도 auto)
                self.tool_choice = "auto"
                res = await self._create(messages, tools)
        except APIError as e:
            raise LLMError("LLM_UNAVAILABLE", f"AI 응답을 받지 못했어요. ({type(e).__name__})") from e
        return from_openai_message(res.choices[0].message)
