"""F1-05 긴 대화 요약."""
from app.agent.context import build_messages
from app.agent.summary import compress_history


def _hist(n: int, size: int = 100):
    out = []
    for i in range(n):
        out.append({"role": "user", "content": f"질문{i} " + "가" * size})
        out.append({"role": "assistant", "content": f"답{i} " + "나" * size})
    return out


def test_under_budget_is_untouched():
    h = _hist(3)
    summary, recent = compress_history(h, 10_000)
    assert summary is None and recent == h


def test_over_budget_folds_old_messages():
    h = _hist(30)
    summary, recent = compress_history(h, 1000)
    assert summary and "질문29" not in summary and "답" in summary
    assert recent[-1] == h[-1] and recent[0]["role"] == "user"
    assert sum(len(m["content"]) for m in recent) <= 1000 + 300  # 예산 근처
    assert len(summary) <= 1600 and summary.startswith("(앞부분 생략)")


def test_min_recent_kept_even_with_tiny_budget():
    summary, recent = compress_history(_hist(10, 500), 10)
    assert len(recent) >= 4


def test_summary_injected_into_system_prompt():
    msgs = build_messages([{"role": "user", "content": "안녕"}], summary="- 사용자: 예전 이야기")
    assert "앞부분 요약" in msgs[0]["content"] and "예전 이야기" in msgs[0]["content"]
