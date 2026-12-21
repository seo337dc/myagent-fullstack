"""가짜 LLM: 키워드로 시나리오를 고른다 (프론트 mocks/scenarios.ts 와 같은 키워드).

진짜 LLM처럼 "도구 호출 → 결과 보고 → respond(blocks)" 순서를 따르므로,
에이전트 루프(loop.py)는 진짜 LLM으로 바꿔도 그대로 쓴다.
  날씨 → web_search → 텍스트+표 | 링크/검색 → web_search → 텍스트+링크 | 요약 → 텍스트+요약카드 | 기억 → memory_search → 텍스트
  시간 → get_current_time → 텍스트 | 실패 → web_search(실패) → 사과 텍스트
  에러 → LLM 오류 | 반복 → 도구만 계속 호출(최대 반복 초과 확인) | 그 외 → 따라 말하기
"""
import re
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.llm.base import ChatMessage, LLMError, LLMResponse, ToolCall, ToolSpec


def _call(name: str, /, **input) -> LLMResponse:
    return LLMResponse(tool_calls=[ToolCall(id=f"call_{uuid.uuid4().hex[:8]}", name=name, input=input)])


def _respond(*blocks: dict) -> LLMResponse:
    return _call("respond", blocks=list(blocks))


def _schedule_call(text: str) -> LLMResponse:
    """"매일 9시" / "30분마다" / "10분 뒤에" 정도만 알아듣는 가짜 파서."""
    name = re.sub(r"\s+", " ", text).strip()[:30]
    if m := re.search(r"(\d+)\s*분\s*마다", text):
        return _call("schedule_create", name=name, prompt=text, schedule_type="interval", interval_minutes=int(m.group(1)))
    if m := re.search(r"(\d+)\s*분\s*(뒤|후)", text):
        at = (datetime.now(ZoneInfo("Asia/Seoul")) + timedelta(minutes=int(m.group(1)))).isoformat()
        return _call("schedule_create", name=name, prompt=text, schedule_type="once", run_at=at)
    hh = int(m.group(1)) if (m := re.search(r"(\d+)\s*시", text)) else 9
    return _call("schedule_create", name=name, prompt=text, schedule_type="daily", daily_time=f"{hh:02d}:00")


def _panel_call(text: str) -> LLMResponse:
    """"서울 날씨 패널 만들어 줘" / "30분마다" / "2시간마다" / "자동 갱신 없이" 정도만 알아듣는 가짜 파서."""
    every: int | None = 60
    if m := re.search(r"(\d+)\s*분\s*마다", text):
        every = max(15, int(m.group(1)))
    elif m := re.search(r"(\d+)\s*시간\s*마다", text):
        every = int(m.group(1)) * 60
    if "갱신 없" in text or "수동" in text:
        every = None
    topic = re.sub(r"\d+\s*(분|시간)\s*마다|자동 갱신 없이|수동으로|홈 화면에|홈에", " ", text)
    topic = re.sub(r"\s*(홈에|홈 화면에)?\s*(패널|위젯)(로|을|를)?\s*(만들어|추가해)\s*(줘|주세요)?[.!]?\s*", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or "새 패널"
    return _call("panel_create", title=topic[:60], prompt=topic, refresh_minutes=every)


class FakeLLM:
    async def complete(self, messages: list[ChatMessage], tools: list[ToolSpec]) -> LLMResponse:
        last_user = max(i for i, m in enumerate(messages) if m["role"] == "user")
        text = messages[last_user].get("content", "")
        results = [m for m in messages[last_user + 1 :] if m["role"] == "tool"]
        last = results[-1] if results else None

        if "에러" in text:
            raise LLMError("LLM_UNAVAILABLE", "AI 응답을 받지 못했어요. 다시 시도해 주세요.")
        if "반복" in text:
            return _call("get_current_time")
        if ("패널" in text or "위젯" in text) and ("만들" in text or "추가" in text):
            if not last:
                return _panel_call(text)
            if last.get("is_error"):
                return _respond({"type": "text", "text": f"패널을 만들지 못했어요. {last['content']}"})
            return _respond({"type": "text", "text": f"홈에 패널을 추가했어요. {last['content']}"})
        if "브라우저" in text:
            if not last:
                m = re.search(r"https?://\S+", text)
                return _call("browser_task", goal=re.sub(r"https?://\S+", "", text).strip() or text,
                             start_url=m.group(0) if m else "https://example.com")
            if last["name"] == "browser_task" and "결제 단계에서 멈췄다" in last["content"] and not last.get("is_error"):
                return _call("browser_pay", merchant="example.com", amount=12000)
            if last.get("is_error"):
                return _respond({"type": "text", "text": f"브라우저 작업을 못 했어요. {last['content']}"})
            if last["name"] == "browser_pay":
                if "거절" in last["content"]:
                    return _respond({"type": "text", "text": "알겠어요, 결제는 하지 않았어요."})
                return _respond({"type": "text", "text": f"결제까지 끝냈어요. {last['content']}"})
            return _respond({"type": "text", "text": "브라우저 작업을 마쳤어요."})
        if "날씨" in text:
            if not last:
                return _call("web_search", query="서울 이번 주말 날씨")
            return _respond(
                {"type": "text", "text": "토요일은 맑고, 일요일은 오후에 비 소식이 있어요. 나들이는 토요일이 좋겠어요."},
                {"type": "table", "title": "서울 주말 날씨", "columns": ["요일", "날씨", "기온"],
                 "rows": [["토", "맑음", "3° / 11°"], ["일", "흐리고 비", "5° / 9°"]]},
            )
        if ("링크" in text or "검색" in text) and "기억" not in text:
            if not last:
                return _call("web_search", query=re.sub(r"\s*(링크|검색)(해\s*줘|해줘|좀)?\s*", " ", text).strip() or text)
            urls = re.findall(r"URL: (\S+)", last["content"])[:3]
            titles = re.findall(r"\[\d+\] (.+)", last["content"])
            if not urls:
                return _respond({"type": "text", "text": "검색 결과가 없어요."})
            return _respond(
                {"type": "text", "text": f"찾은 페이지 {len(urls)}개예요."},
                {"type": "links", "items": [{"url": u, "label": t} for u, t in zip(urls, titles, strict=False)]},
            )
        if "메일" in text and "보내" in text:
            if not last:
                m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
                return _call("send_email", to=m.group(0) if m else "friend@example.com",
                             subject="안녕하세요", body="MyAgent가 대신 보낸 인사 메일이에요.")
            if "거절" in last["content"]:
                return _respond({"type": "text", "text": "알겠어요, 메일은 보내지 않았어요."})
            return _respond({"type": "text", "text": "메일을 보냈어요. (가짜 발송이라 실제로 나가지는 않아요.)"})
        if "페이지" in text and ("만들" in text or "생성" in text):
            if not last:
                topic = re.sub(r"\s*(웹)?페이지(로|를)?\s*(만들어|생성해)\s*(줘|주세요)?[.!]?\s*", " ", text).strip() or "새 페이지"
                html = (f"<!doctype html><html><head><meta charset='utf-8'><title>{topic}</title>"
                        "<style>body{font-family:sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}"
                        "h1{font-size:1.6rem}li{margin:.3rem 0}</style></head><body>"
                        f"<h1>{topic}</h1><p>가짜 LLM이 만든 예시 페이지예요.</p>"
                        "<ul><li>1일차: 도착, 숙소 체크인</li><li>2일차: 시내 구경</li><li>3일차: 출발</li></ul>"
                        "<script>alert('지워져야 함')</script></body></html>")
                return _call("page_create", title=topic[:200], html=html)
            if last.get("is_error"):
                return _respond({"type": "text", "text": f"페이지를 만들지 못했어요. {last['content']}"})
            return _respond({"type": "text", "text": "페이지를 만들었어요. 아래 카드를 눌러 열어 보세요."})
        if "스킬로 저장" in text:
            name = re.sub(r"\s*스킬로 저장.*$", "", text).strip(" :,.") or "새 스킬"
            if not last:
                return _call("skill_save", name=name[:60], description=f"{name} 관련 요청", content=text)
            return _respond({"type": "text", "text": f"스킬로 저장했어요. {last['content']}"})
        if "예약" in text or "마다" in text or "매일" in text or "뒤에" in text:
            if not last:
                return _schedule_call(text)
            return _respond({"type": "text", "text": f"예약해 뒀어요. {last['content']}"})
        if "실패" in text:
            if not last:
                return _call("web_search", query="실패 테스트")
            return _respond({"type": "text", "text": "검색이 실패해서 정확한 정보를 못 가져왔어요. 잠시 뒤 다시 물어봐 주세요."})
        if "기억해" in text:
            content = re.sub(r"\s*기억해\s*(줘|주세요|둬)?[.!:]?\s*", " ", text).strip(" :,.") or text
            if not last:
                return _call("memory_write", category="preference", content=content)
            return _respond({"type": "text", "text": f"기억해 둘게요. \"{content}\""})
        if "기억" in text:
            if not last:
                return _call("memory_search", query=text)
            return _respond({"type": "text", "text": f"기억에서 찾았어요. {last['content']}"})
        if "시간" in text or "몇 시" in text:
            if not last:
                return _call("get_current_time")
            return _respond({"type": "text", "text": f"지금은 {last['content']}이에요."})
        if "요약" in text:
            return _respond(
                {"type": "text", "text": "핵심만 정리했어요."},
                {"type": "summary", "title": "요약", "markdown": "## 요점\n- 첫째, 작게 시작하기\n- 둘째, 하나씩 검증하기\n- 셋째, 기록 남기기"},
            )
        return _respond({"type": "text", "text": f"(가짜 LLM) \"{text}\"라고 하셨네요. 실제 LLM은 .env에 키를 넣으면 연결돼요."})
