"""최종 답변 도구 respond(blocks). LLM은 반드시 이 도구로 답을 끝낸다 → 서버가 블록 형식을 검증할 수 있다."""
import re

from pydantic import ValidationError

from app.llm.base import ToolSpec
from app.schemas.blocks import Block, BlockList, LinksBlock

RESPOND = "respond"

RESPOND_SPEC = ToolSpec(
    name=RESPOND,
    description="사용자에게 최종 답변을 보낸다. 답은 반드시 이 도구로 끝낸다. blocks는 text/table/summary/links.",
    input_schema={
        "type": "object",
        "properties": {"blocks": BlockList.json_schema()},
        "required": ["blocks"],
    },
)


URL_RE = re.compile(r"https?://[^\s\"'<>()\[\]]+")


def find_urls(text: str) -> set[str]:
    return {u.rstrip(".,;:") for u in URL_RE.findall(text or "")}


def _norm(url: str) -> str:
    return url.rstrip("/")


def parse_blocks(raw: object, allowed_urls: set[str] | None = None) -> tuple[list[Block] | None, str | None]:
    """(블록, 오류 메시지). 오류면 LLM에게 돌려줘 다시 쓰게 한다.

    allowed_urls: links 블록의 URL은 도구 결과·사용자 말에 나온 것만 허용 (지어낸 링크 방지).
    """
    try:
        blocks = BlockList.validate_python(raw)
    except ValidationError as e:
        return None, f"blocks 형식 오류: {e.errors()[:3]}"
    if not blocks:
        return None, "blocks가 비어 있어요. 최소 1개가 필요해요."
    if allowed_urls is not None:
        allowed = {_norm(u) for u in allowed_urls}
        bad = [i.url for b in blocks if isinstance(b, LinksBlock) for i in b.items if _norm(i.url) not in allowed]
        if bad:
            return None, f"links에 도구 결과에 없는 URL이 있어요: {bad[:3]}. 검색·읽기 결과에 나온 URL만 쓰세요."
    return blocks, None
