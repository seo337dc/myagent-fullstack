"""긴 대화 요약 (F1-05): 토큰 예산(글자 수로 근사)을 넘으면 오래된 메시지를 짧은 요약으로 바꾼다.

프론트로 치면 가상 스크롤: 화면(=LLM 입력)에는 최근 것만 그리고, 위쪽은 '요약 한 줄'로 접어 둔다.
요약은 규칙 기반(각 메시지 앞부분 발췌). LLM 요약은 비용·지연 때문에 나중 과제.
"""
from app.llm.base import ChatMessage

MIN_RECENT = 4  # 예산이 작아도 최근 이만큼은 항상 원문으로
SNIPPET = 80  # 메시지 하나당 발췌 글자 수
SUMMARY_MAX = 1500  # 요약 전체 상한


def _size(m: ChatMessage) -> int:
    return len(m.get("content") or "")


def compress_history(history: list[ChatMessage], budget_chars: int) -> tuple[str | None, list[ChatMessage]]:
    """(요약 또는 None, 원문으로 남길 최근 메시지). 최근 것부터 예산만큼 채운다."""
    total = sum(_size(m) for m in history)
    if total <= budget_chars or len(history) <= MIN_RECENT:
        return None, history
    used, keep = 0, 0
    for m in reversed(history):
        if keep >= MIN_RECENT and used + _size(m) > budget_chars:
            break
        used += _size(m)
        keep += 1
    old, recent = history[:-keep], history[-keep:]
    # 대화는 user로 시작하는 게 안전 (일부 LLM이 assistant 시작을 거부)
    while recent and recent[0]["role"] != "user" and old is not None and len(recent) > 1:
        old.append(recent.pop(0))
    if not old:
        return None, history
    lines = []
    for m in old:
        who = "사용자" if m["role"] == "user" else "에이전트"
        text = " ".join((m.get("content") or "").split())
        if text:
            lines.append(f"- {who}: {text[:SNIPPET]}{'…' if len(text) > SNIPPET else ''}")
    dropped = False
    while len("\n".join(lines)) > SUMMARY_MAX and len(lines) > 1:  # 너무 길면 가장 오래된 줄부터 통째로 버린다
        lines.pop(0)
        dropped = True
    summary = ("(앞부분 생략)\n" if dropped else "") + "\n".join(lines)
    return summary, recent
