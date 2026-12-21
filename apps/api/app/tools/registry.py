"""도구 등록소. @tool 데코레이터로 함수를 등록하면 LLM에 줄 스펙(JSON Schema)이 자동으로 만들어진다.

프론트로 치면: 라우트 테이블. 이름 → 실행 함수 + 입력 타입.
"""
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

from app.llm.base import ToolSpec


@dataclass
class ToolOutput:
    content: str  # LLM에게 돌려줄 결과
    summary: str  # 화면 진행 카드에 보일 한 줄 ("5건 찾음")
    blocks: list[Any] = field(default_factory=list)  # 답변 끝에 서버가 붙일 카드 (F12 PageBlock 등)
    events: list[Any] = field(default_factory=list)  # 결과 직전에 흘려보낼 진행 이벤트 (F10 BrowserProgress, id는 루프가 채움)


class ToolFailed(Exception):
    """도구가 의도적으로 실패를 알릴 때 (네트워크 오류 등)."""


@dataclass
class Tool:
    name: str
    description: str
    input_model: type[BaseModel]
    func: Callable[[Any], Awaitable[ToolOutput]]
    summarize_input: Callable[[Any], str]
    requires_approval: bool = False  # F7(2단계)에서 사용


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def tool(self, name: str, description: str, input_model: type[BaseModel],
             summarize_input: Callable[[Any], str] = lambda _: "", requires_approval: bool = False):
        def deco(func):
            self._tools[name] = Tool(name, description, input_model, func, summarize_input, requires_approval)
            return func
        return deco

    def specs(self) -> list[ToolSpec]:
        return [
            ToolSpec(name=t.name, description=t.description, input_schema=t.input_model.model_json_schema())
            for t in self._tools.values()
        ]

    def requires_approval(self, name: str) -> bool:
        t = self._tools.get(name)
        return bool(t and t.requires_approval)

    def summarize(self, name: str, raw_input: dict) -> str:
        t = self._tools.get(name)
        if not t:
            return name
        try:
            return t.summarize_input(t.input_model.model_validate(raw_input))
        except ValidationError:
            return name

    async def run(self, name: str, raw_input: dict) -> tuple[bool, ToolOutput]:
        # 승인 필요 도구는 루프가 멈춰서 사람 승인을 받은 뒤에만 여기로 온다 (ChatService.decide_approval)
        """(성공 여부, 결과). 예외를 밖으로 던지지 않는다 → 루프가 LLM에게 실패를 알려 스스로 수습하게."""
        t = self._tools.get(name)
        if not t:
            return False, ToolOutput(f"알 수 없는 도구: {name}", "알 수 없는 도구")
        try:
            args = t.input_model.model_validate(raw_input)
        except ValidationError as e:
            return False, ToolOutput(f"입력 오류: {e.errors()[:2]}", "입력 오류")
        try:
            return True, await t.func(args)
        except ToolFailed as e:
            return False, ToolOutput(str(e), str(e))
        except Exception:
            return False, ToolOutput("도구 실행 중 오류가 났어요.", "오류")
