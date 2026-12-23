"""BrowserDriver 인터페이스. 프론트로 치면 fetch를 감싼 API 클라이언트 인터페이스 — 테스트에선 가짜, 운영에선 Playwright."""
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal, Protocol

StepKind = Literal["open", "click", "type", "read", "payment", "done"]


@dataclass
class BrowserStep:
    kind: StepKind
    description: str  # "상품 페이지 여는 중" (진행 카드에 보일 한 줄)
    url: str | None = None
    screenshot: str | None = None  # data URL 또는 이미지 주소. 가짜 드라이버는 None
    # payment 단계일 때만: 결제하려는 곳·금액 (결제는 browser_pay 도구 + F6 승인으로만)
    merchant: str | None = None
    amount: int | None = None


class BrowserDriver(Protocol):
    def run(self, goal: str, start_url: str) -> AsyncIterator[BrowserStep]:
        """목표를 향해 한 단계씩 진행하며 BrowserStep을 낸다. payment 단계가 나오면 거기서 멈춘다."""
        ...

    async def pay(self, merchant: str, amount: int) -> str:
        """사람이 승인한 뒤에만 불리는 결제 실행. 결과 한 줄을 돌려준다."""
        ...


class BrowserUnavailable(Exception):
    """드라이버를 쓸 수 없을 때 (Playwright 미설치 등). 메시지는 사용자에게 그대로 보인다."""
