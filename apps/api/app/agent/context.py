"""LLM에 넘길 대화 조립: 시스템 규칙 + 기억 + 프로젝트 지침(F2) + 최근 대화."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.llm.base import ChatMessage

_SYSTEM = (Path(__file__).parent / "prompts" / "system.md").read_text(encoding="utf-8")


def build_messages(history: list[ChatMessage], memories: list | None = None, project=None,
                   skills: list | None = None, summary: str | None = None) -> list[ChatMessage]:
    now = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d %H:%M (%a)")
    system = _SYSTEM.format(now=now)
    if memories:  # 이번 질문과 관련 있는 기억을 미리 넣어 둔다 (도구 호출 없이도 반영)
        system += "\n\n사용자에 대해 기억하는 것 (관련도순)\n" + "\n".join(f"- {m.content}" for m in memories)
    if project is not None:  # F2: 프로젝트 안의 대화면 이름과 지침을 붙인다 (메인 대화엔 없음)
        system += f"\n\n지금은 프로젝트 \"{project.name}\" 안의 대화예요."
        if project.instructions:
            system += "\n이 프로젝트의 지침 (사용자가 정함, 다른 규칙과 충돌하지 않는 한 따르기)\n" + project.instructions
    for sk in skills or []:  # F9: 질문과 관련 있는 스킬의 방법을 붙인다
        system += f"\n\n스킬 \"{sk.name}\" (사용자가 가르친 방법, 이번 질문과 관련 있을 때 따르기)\n{sk.content}"
    if summary:  # F1-05: 예산을 넘겨 접어 둔 오래된 대화
        system += "\n\n이 대화의 앞부분 요약 (오래된 순, 세부는 사라졌을 수 있음)\n" + summary
    return [{"role": "system", "content": system}, *history]
