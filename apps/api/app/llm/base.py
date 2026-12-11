"""LLM 공통 인터페이스. 가짜(fake)·OpenAI·Anthropic이 모두 이 모양을 따른다."""
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, TypedDict


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict[str, Any]


@dataclass
class LLMResponse:
    tool_calls: list[ToolCall] = field(default_factory=list)
    text: str | None = None  # 도구 없이 글로만 답했을 때


class ToolSpec(TypedDict):
    name: str
    description: str
    input_schema: dict[str, Any]  # JSON Schema


class ChatMessage(TypedDict, total=False):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    tool_calls: list[ToolCall]  # role=assistant
    tool_call_id: str  # role=tool
    name: str  # role=tool
    is_error: bool  # role=tool


class LLMError(Exception):
    def __init__(self, code: str, message: str, retryable: bool = True):
        super().__init__(message)
        self.code, self.message, self.retryable = code, message, retryable


class LLMClient(Protocol):
    async def complete(self, messages: list[ChatMessage], tools: list[ToolSpec]) -> LLMResponse: ...
