"""실제 Playwright 드라이버 자리 (선택 설치). `uv sync --extra browser && uv run playwright install chromium` 후 BROWSER_DRIVER=playwright.
이번 단계에서는 골격만 — 설치 안 됐거나 아직 구현 전이면 BrowserUnavailable로 안내한다."""
from collections.abc import AsyncIterator

from app.browser.driver import BrowserStep, BrowserUnavailable


class PlaywrightBrowserDriver:
    def __init__(self) -> None:
        try:
            import playwright  # noqa: F401
        except ImportError as e:
            raise BrowserUnavailable("Playwright가 설치돼 있지 않아요. docs/design/stage3-s3-3-browser-v1.md의 설치 방법을 따라 주세요.") from e

    async def run(self, goal: str, start_url: str) -> AsyncIterator[BrowserStep]:
        raise BrowserUnavailable("Playwright 드라이버는 아직 구현 전이에요 (골격만 있음).")
        yield  # pragma: no cover  (async generator 표시)

    async def pay(self, merchant: str, amount: int) -> str:
        raise BrowserUnavailable("Playwright 드라이버는 아직 구현 전이에요 (골격만 있음).")
