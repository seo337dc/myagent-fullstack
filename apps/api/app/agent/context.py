"""LLM에 넘길 대화 조립: 시스템 규칙 + (나중에) 기억 + 최근 대화."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.llm.base import ChatMessage

_SYSTEM = (Path(__file__).parent / "prompts" / "system.md").read_text(encoding="utf-8")


def build_messages(history: list[ChatMessage], memories: list | None = None) -> list[ChatMessage]:
    now = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d %H:%M (%a)")
    system = _SYSTEM.format(now=now)
    if memories:  # 이번 질문과 관련 있는 기억을 미리 넣어 둔다 (도구 호출 없이도 반영)
        system += "\n\n사용자에 대해 기억하는 것 (관련도순)\n" + "\n".join(f"- {m.content}" for m in memories)
    return [{"role": "system", "content": system}, *history]
