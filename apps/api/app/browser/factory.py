from app.browser.driver import BrowserDriver
from app.browser.fake import FakeBrowserDriver
from app.config import Settings


def build_browser(settings: Settings) -> BrowserDriver:
    """BROWSER_DRIVER=playwright 이고 설치돼 있으면 실제, 아니면 가짜 (LLM·검색과 같은 폴백 규칙)."""
    if settings.browser_driver == "playwright":
        from app.browser.driver import BrowserUnavailable
        from app.browser.playwright_driver import PlaywrightBrowserDriver

        try:
            return PlaywrightBrowserDriver()
        except BrowserUnavailable:
            pass
    return FakeBrowserDriver()
