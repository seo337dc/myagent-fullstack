"""임베딩(embedding) = 글을 숫자 벡터로 바꾸기. 뜻이 비슷한 글은 벡터 방향도 비슷 → 코사인 유사도로 검색.

- OpenAIEmbedder: text-embedding-3-small (1536차원). base_url을 바꾸면 Gemini·Ollama(OpenAI 호환)에도 그대로 사용
  · Gemini gemini-embedding-001(3072) → 앞 1536개만 쓰고 다시 정규화 (이 모델은 앞부분만 잘라 써도 되게 학습됨, MRL)
  · Ollama nomic-embed-text(768) → 뒤를 0으로 채워 1536 (0을 붙여도 코사인 유사도는 그대로)
  → DB 컬럼 Vector(1536)과 마이그레이션은 그대로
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


def fit_dim(v: list[float], dim: int = DIM) -> list[float]:
    """길이를 dim으로 맞춘다: 길면 앞부분만(MRL), 짧으면 0으로 채움. 결과는 정규화."""
    v = list(v[:dim]) + [0.0] * max(0, dim - len(v))
    return _normalize(v)


class OpenAIEmbedder:
    def __init__(self, api_key: str, model: str = "text-embedding-3-small",
                 base_url: str | None = None, send_dimensions: bool = True):
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url or None)
        self.model = model
        # OpenAI는 dimensions 파라미터로 1536을 바로 받는다. 호환 서버는 지원이 제각각이라 안 보내고 fit_dim으로 맞춤
        self.send_dimensions = send_dimensions

    async def embed(self, texts: list[str]) -> list[list[float]]:
        kw = {"dimensions": DIM} if self.send_dimensions else {}
        res = await self.client.embeddings.create(model=self.model, input=texts, **kw)
        return [fit_dim(d.embedding) for d in res.data]


def build_embedder(settings) -> Embedder:
    """Anthropic은 임베딩 API가 없음. embedding_provider=auto면 OpenAI 키 → Gemini 키 → 가짜 순."""
    p = getattr(settings, "embedding_provider", "auto")
    if p == "auto":
        p = "openai" if settings.openai_api_key else "gemini" if settings.gemini_api_key else "fake"
    if p == "openai" and settings.openai_api_key:
        return OpenAIEmbedder(settings.openai_api_key, settings.embedding_model,
                              base_url=settings.openai_base_url)
    if p == "gemini" and settings.gemini_api_key:
        return OpenAIEmbedder(settings.gemini_api_key, settings.gemini_embedding_model,
                              base_url=settings.gemini_base_url, send_dimensions=False)
    if p == "ollama":
        return OpenAIEmbedder("ollama", settings.ollama_embedding_model,
                              base_url=settings.ollama_base_url, send_dimensions=False)
    return FakeEmbedder()
