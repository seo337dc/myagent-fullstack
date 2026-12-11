"""FC2 자동 기억 추출: 사용자 말에서 '앞으로도 쓸 만한 사실'만 뽑는다.

- RuleExtractor: 가짜 LLM 모드용. 몇 가지 말투 패턴만 잡는다.
- LLMExtractor: 실제 LLM에게 save_memories 도구로 답하게 한다.
"""
import re
from typing import Protocol

from pydantic import ValidationError

from app.llm.base import LLMClient, LLMError, ToolSpec
from app.schemas.memories import MemoryDraft


class Extractor(Protocol):
    async def extract(self, user_text: str) -> list[MemoryDraft]: ...


_RULES: list[tuple[str, str, str]] = [
    # (정규식, 카테고리, 저장 문장 틀) — 위에서부터 먼저 맞는 것 하나만
    (r"내 이름은\s*(\S+?)(?:이야|야|입니다|이에요|예요)?[.!]?$", "profile", "이름은 {0}"),
    (r"^(?:나는\s+|저는\s+)?(.+?)\s*알레르기", "profile", "{0} 알레르기가 있음"),
    (r"^(?:나는\s+|저는\s+)?(.+?)\s*좋아(?:해|해요|합니다)", "preference", "좋아하는 것: {0}"),
    (r"^(?:나는\s+|저는\s+)?(.+?)\s*싫어(?:해|해요|합니다)?", "preference", "싫어하는 것: {0}"),
    (r"^(?:나는|저는)\s*(.+?)(?:이야|야|입니다|이에요|예요)[.!]?$", "profile", "사용자는 {0}"),
]


def _strip_particle(word: str) -> str:
    """끝의 조사 떼기: 을/를/은/는은 항상, 이/가는 남는 글자가 2자 이상일 때만 ('오이'는 그대로)."""
    if len(word) >= 2 and word[-1] in "을를은는":
        return word[:-1]
    if len(word) >= 3 and word[-1] in "이가":
        return word[:-1]
    return word


class RuleExtractor:
    async def extract(self, user_text: str) -> list[MemoryDraft]:
        text = user_text.strip()
        if text.endswith("?") or "기억해" in text:  # 질문·명시 저장은 제외 (명시 저장은 도구가 처리)
            return []
        for pattern, category, tmpl in _RULES:
            m = re.search(pattern, text)
            if m and m.group(1).strip():
                return [MemoryDraft(category=category, content=tmpl.format(_strip_particle(m.group(1).strip())))]
        return []


EXTRACT_PROMPT = """너는 기억 추출기다. 사용자의 마지막 말에서 앞으로의 대화에 쓸 만한 '오래가는 사실'만 뽑는다.
- profile: 이름, 직업, 사는 곳, 알레르기 등 / preference: 취향·답변 방식 선호 / person: 사용자 주변 사람 / ongoing: 진행 중인 일
- 일회성 질문·잡담·추측은 뽑지 않는다. 없으면 빈 배열.
- content는 3인칭 한 문장 (예: "사용자는 커피보다 차를 좋아함").
반드시 save_memories 도구로 답한다."""

SAVE_SPEC = ToolSpec(
    name="save_memories",
    description="추출한 기억 목록을 저장한다.",
    input_schema={
        "type": "object",
        "properties": {"items": {"type": "array", "items": {
            "type": "object",
            "properties": {"category": {"type": "string", "enum": ["profile", "preference", "person", "ongoing"]},
                           "content": {"type": "string"}},
            "required": ["category", "content"]}}},
        "required": ["items"],
    },
)


class LLMExtractor:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def extract(self, user_text: str) -> list[MemoryDraft]:
        try:
            res = await self.llm.complete(
                [{"role": "system", "content": EXTRACT_PROMPT}, {"role": "user", "content": user_text}], [SAVE_SPEC])
        except LLMError:
            return []
        out: list[MemoryDraft] = []
        for call in res.tool_calls:
            if call.name != "save_memories":
                continue
            for item in (call.input.get("items") or [])[:5]:
                try:
                    out.append(MemoryDraft.model_validate(item))
                except ValidationError:
                    continue
        return out
