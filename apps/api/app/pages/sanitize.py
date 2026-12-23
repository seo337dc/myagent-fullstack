"""F12 페이지 HTML 정리 (S3-1). LLM이 만든 HTML을 저장하기 전에 위험한 부분을 지운다.

프론트로 치면 DOMPurify를 서버에서 한 번 돌리는 것. 화면에서는 한 번 더 막는다
(iframe sandbox에 allow-scripts 없음 + /html 응답에 CSP) → 두 겹 방어.

  지우는 태그(안의 내용까지): script, iframe, frame, frameset, object, embed, applet, noscript, template
  지우는 태그(태그만, 안의 글은 남김): base, link, meta(refresh 등), form, input, button, textarea, select
  지우는 속성: on*(onclick 등), srcdoc, formaction, style 안의 expression()/javascript:
  링크 주소: javascript:/vbscript:/data: 는 지움 (단 img src의 data:image/* 는 허용)
"""
import re
from html import escape
from html.parser import HTMLParser

DROP_WITH_CONTENT = {"script", "iframe", "frame", "frameset", "object", "embed", "applet", "noscript", "template"}
DROP_TAG_ONLY = {"base", "link", "meta", "form", "input", "button", "textarea", "select", "option"}
VOID = {"area", "br", "col", "hr", "img", "source", "track", "wbr", "base", "link", "meta", "input"}
URL_ATTRS = {"href", "src", "action", "xlink:href", "poster", "background", "cite", "data"}
BAD_URL = re.compile(r"^\s*(javascript|vbscript|data):", re.I)
DATA_IMAGE = re.compile(r"^\s*data:image/(png|jpe?g|gif|webp);", re.I)
BAD_STYLE = re.compile(r"expression\s*\(|javascript:|@import", re.I)


class _Cleaner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.out: list[str] = []
        self.skip_depth = 0  # DROP_WITH_CONTENT 안에 있는 동안 > 0
        self.removed = 0

    def _attrs(self, tag: str, attrs: list[tuple[str, str | None]]) -> str:
        kept = []
        for name, value in attrs:
            n = name.lower()
            v = value or ""
            if n.startswith("on") or n in {"srcdoc", "formaction"}:
                self.removed += 1
                continue
            if n in URL_ATTRS and BAD_URL.match(v) and not (tag == "img" and n == "src" and DATA_IMAGE.match(v)):
                self.removed += 1
                continue
            if n == "style" and BAD_STYLE.search(v):
                self.removed += 1
                continue
            kept.append(f' {n}="{escape(v, quote=True)}"' if value is not None else f" {n}")
        return "".join(kept)

    def handle_starttag(self, tag, attrs):
        if tag in DROP_WITH_CONTENT:
            self.removed += 1
            if tag not in VOID:
                self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag in DROP_TAG_ONLY:
            self.removed += 1
            return
        self.out.append(f"<{tag}{self._attrs(tag, attrs)}>")

    def handle_startendtag(self, tag, attrs):
        if self.skip_depth or tag in DROP_WITH_CONTENT or tag in DROP_TAG_ONLY:
            self.removed += 1
            return
        self.out.append(f"<{tag}{self._attrs(tag, attrs)} />")

    def handle_endtag(self, tag):
        if tag in DROP_WITH_CONTENT:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth or tag in DROP_TAG_ONLY or tag in VOID:
            return
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self.skip_depth:
            return
        # <style> 안의 위험한 CSS 도 막는다
        if self.lasttag == "style" and BAD_STYLE.search(data):
            self.removed += 1
            data = BAD_STYLE.sub("/*removed*/", data)
        self.out.append(data)

    def handle_entityref(self, name):
        if not self.skip_depth:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self.skip_depth:
            self.out.append(f"&#{name};")

    def handle_comment(self, data):
        self.removed += 0  # 주석은 버림 (조건부 주석 트릭 방지)

    def handle_decl(self, decl):
        if not self.skip_depth:
            self.out.append(f"<!{decl}>")


def sanitize_html(html: str) -> tuple[str, int]:
    """(정리된 HTML, 지운 개수)."""
    c = _Cleaner()
    c.feed(html)
    c.close()
    return "".join(c.out), c.removed
