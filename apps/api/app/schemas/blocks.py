"""F5 답변 블록. 프론트 types/blocks.ts 와 1:1 (TS의 discriminated union = Pydantic의 Field(discriminator))."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter


class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    text: str


class TableBlock(BaseModel):
    type: Literal["table"] = "table"
    title: str
    columns: list[str] = Field(min_length=1)
    rows: list[list[str]]


class SummaryBlock(BaseModel):
    type: Literal["summary"] = "summary"
    title: str
    markdown: str


class LinkItem(BaseModel):
    url: str = Field(pattern=r"^https?://")
    label: str
    image_url: str | None = None


class LinksBlock(BaseModel):
    type: Literal["links"] = "links"
    items: list[LinkItem] = Field(min_length=1, max_length=3)


class ApprovalBlock(BaseModel):
    """F6 승인 카드. LLM이 만드는 게 아니라 서버가 승인 요청을 만들 때 넣는다 (그래서 respond 스펙엔 없음)."""
    type: Literal["approval"] = "approval"
    approval_id: str
    tool: str
    summary: str
    details: dict[str, str] = {}
    status: Literal["pending", "approved", "rejected", "expired"] = "pending"


class PageBlock(BaseModel):
    """F12 페이지 카드. page_create 도구가 성공하면 서버가 답변 끝에 붙인다 (LLM respond 스펙엔 없음)."""
    type: Literal["page"] = "page"
    page_id: str
    title: str
    url: str  # 화면 경로 /p/{id}


Block = Annotated[TextBlock | TableBlock | SummaryBlock | LinksBlock, Field(discriminator="type")]  # LLM이 쓸 수 있는 것
BlockList = TypeAdapter(list[Block])
EventBlock = Annotated[TextBlock | TableBlock | SummaryBlock | LinksBlock | PageBlock, Field(discriminator="type")]  # SSE block 이벤트용
StoredBlock = Annotated[TextBlock | TableBlock | SummaryBlock | LinksBlock | ApprovalBlock | PageBlock, Field(discriminator="type")]
StoredBlockList = TypeAdapter(list[StoredBlock])  # 저장·화면용: 승인·페이지 카드 포함
