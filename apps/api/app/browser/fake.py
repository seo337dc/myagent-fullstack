"""가짜 브라우저. 실제 사이트에 접속하지 않고 정해진 단계를 낸다.
목표에 '결제/주문/구매'가 있으면 마지막에 payment 단계(금액 12,000원)로 멈춘다."""
from collections.abc import AsyncIterator
from urllib.parse import urlparse

from app.browser.driver import BrowserStep

PAY_WORDS = ("결제", "주문", "구매", "예약금")


class FakeBrowserDriver:
    def __init__(self) -> None:
        self.paid: list[tuple[str, int]] = []

    async def run(self, goal: str, start_url: str) -> AsyncIterator[BrowserStep]:
        host = urlparse(start_url).hostname or start_url
        yield BrowserStep("open", f"{host} 여는 중", url=start_url)
        yield BrowserStep("read", "화면 읽는 중 (가짜 브라우저)", url=start_url)
        yield BrowserStep("click", "목표와 맞는 항목 누르는 중", url=start_url)
        if any(w in goal for w in PAY_WORDS):
            yield BrowserStep("payment", f"{host} 결제 단계 — 사람 승인 필요", url=start_url,
                              merchant=host, amount=12000)
            return
        yield BrowserStep("done", "끝냈어요 (가짜 브라우저: 실제로는 접속하지 않았어요)", url=start_url)

    async def pay(self, merchant: str, amount: int) -> str:
        self.paid.append((merchant, amount))
        return f"{merchant}에 {amount:,}원 결제했다(가짜 결제)."
