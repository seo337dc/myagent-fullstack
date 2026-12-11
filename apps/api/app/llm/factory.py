"""설정에 따라 LLM 고르기. 키가 없으면 가짜 LLM으로 (앱은 항상 켜진다)."""
from app.config import Settings
from app.llm.base import LLMClient
from app.llm.fake import FakeLLM


def build_llm(s: Settings) -> LLMClient:
    if s.llm_provider == "openai" and s.openai_api_key:
        from app.llm.openai_client import OpenAIClient
        return OpenAIClient(s.openai_api_key, s.openai_model)
    if s.llm_provider == "anthropic" and s.anthropic_api_key:
        from app.llm.anthropic_client import AnthropicClient
        return AnthropicClient(s.anthropic_api_key, s.anthropic_model)
    return FakeLLM()
