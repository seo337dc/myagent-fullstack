"""임베딩(embedding) = 글을 숫자 벡터로 바꾸기. 뜻이 비슷한 글은 벡터 방향도 비슷 → 코사인 유사도로 검색.

- OpenAIEmbedder: text-embedding-3-small (1536차원)
- FakeEmbedder: 키 없이 돌리기 위한 가짜. 글자 1~2개 조각을 해시해서 벡터로 (글자가 많이 겹치면 비슷)
"""
import hashlib
import math
import re
from typing import Protocol

DIM = 1536


class Embedder(Protocol):
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


def _normalize(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=False))  # 둘 다 정규화돼 있으면 내적 = 코사인


class FakeEmbedder:
    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(t) for t in texts]

    @staticmethod
    def _one(text: str) -> list[float]:
        s = re.sub(r"[\s\W_]+", "", text.lower())
        v = [0.0] * DIM
        grams = [s[i : i + 2] for i in range(len(s) - 1)] + list(s)
        for g in grams:
            h = int(hashlib.md5(g.encode()).hexdigest(), 16)
            v[h % DIM] += 1.0 if (h >> 20) & 1 else -1.0
        return _normalize(v)


class OpenAIEmbedder:
    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def embed(self, texts: list[str]) -> list[list[float]]:
        res = await self.client.embeddings.create(model=self.model, input=texts, dimensions=DIM)
        return [d.embedding for d in res.data]


def build_embedder(settings) -> Embedder:
    # Anthropic은 임베딩 API가 없음 → OpenAI 키가 있으면 OpenAI, 없으면 가짜
    if settings.openai_api_key:
        return OpenAIEmbedder(settings.openai_api_key, settings.embedding_model)
    return FakeEmbedder()
