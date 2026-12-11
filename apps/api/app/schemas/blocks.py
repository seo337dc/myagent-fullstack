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


Block = Annotated[TextBlock | TableBlock | SummaryBlock | LinksBlock, Field(discriminator="type")]
BlockList = TypeAdapter(list[Block])
