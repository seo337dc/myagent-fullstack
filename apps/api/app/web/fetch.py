"""web_fetch: 페이지를 가져와 본문 글만 뽑는다.

안전장치 (SSRF 방지): LLM이 시키는 주소라도 내 PC·사내망(localhost, 10.x, 192.168.x …)은 막는다.
"""
import asyncio
import ipaddress
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx

MAX_BYTES = 2_000_000
MAX_CHARS = 8_000


class FetchError(Exception):
    pass


class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.title = ""
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        if tag == "title":
            self._in_title = True
        if tag in {"p", "br", "li", "h1", "h2", "h3", "tr", "div"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.parts.append(data)


def html_to_text(html: str) -> tuple[str, str]:
    p = _TextExtractor()
    p.feed(html)
    text = re.sub(r"[ \t\r\f\v]+", " ", "".join(p.parts))
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    return p.title.strip(), text


async def _check_public(url: str) -> None:
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise FetchError("http(s) 주소만 열 수 있어요.")
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(u.hostname, None)
    except socket.gaierror as e:
        raise FetchError("주소를 찾을 수 없어요.") from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise FetchError("내부 네트워크 주소는 열 수 없어요.")


async def fetch_page(url: str, client: httpx.AsyncClient | None = None, check: bool = True) -> tuple[str, str]:
    """(제목, 본문 글). 본문은 MAX_CHARS에서 자른다."""
    if check:
        await _check_public(url)
    own = client is None
    client = client or httpx.AsyncClient(timeout=15, follow_redirects=True,
                                         headers={"User-Agent": "MyAgent/0.1 (+personal assistant)"})
    try:
        async with client.stream("GET", url) as r:
            if r.status_code >= 400:
                raise FetchError(f"페이지를 열지 못했어요 (HTTP {r.status_code}).")
            ctype = r.headers.get("content-type", "")
            if "html" not in ctype and "text" not in ctype:
                raise FetchError(f"글 페이지가 아니에요 ({ctype or '알 수 없음'}).")
            body = b""
            async for chunk in r.aiter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:
                    break
    except httpx.HTTPError as e:
        raise FetchError(f"연결 실패 ({type(e).__name__})") from e
    finally:
        if own:
            await client.aclose()
    html = body.decode(r.encoding or "utf-8", errors="replace")
    title, text = html_to_text(html) if "html" in ctype else ("", html)
    return title, text[:MAX_CHARS]
