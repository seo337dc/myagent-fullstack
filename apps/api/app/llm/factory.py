"""설정에 따라 LLM 고르기. 키가 없으면 가짜 LLM으로 (앱은 항상 켜진다).

gemini·ollama는 OpenAI와 같은 모양의 API(OpenAI 호환)를 제공 → OpenAIClient에 주소(base_url)만 바꿔 재사용.
(프론트 비유: 같은 axios 인스턴스에 baseURL만 바꿔 다른 서버에 붙이기)
"""
from app.config import Settings
from app.llm.base import LLMClient
from app.llm.fake import FakeLLM


def build_llm(s: Settings) -> LLMClient:
    p = s.llm_provider
    if p == "openai" and s.openai_api_key:
        from app.llm.openai_client import OpenAIClient
        return OpenAIClient(s.openai_api_key, s.openai_model, base_url=s.openai_base_url)
    if p == "gemini" and s.gemini_api_key:
        from app.llm.openai_client import OpenAIClient
        return OpenAIClient(s.gemini_api_key, s.gemini_model, base_url=s.gemini_base_url)
    if p == "ollama":
        from app.llm.openai_client import OpenAIClient
        # Ollama는 키가 필요 없지만 SDK가 빈 값을 싫어해서 아무 글자나 넣는다.
        # 작은 로컬 모델은 tool_choice=required를 잘 못 지켜서 auto로 (글만 오면 루프가 text 블록으로 처리)
        return OpenAIClient("ollama", s.ollama_model, base_url=s.ollama_base_url, tool_choice="auto")
    if p == "anthropic" and s.anthropic_api_key:
        from app.llm.anthropic_client import AnthropicClient
        return AnthropicClient(s.anthropic_api_key, s.anthropic_model)
    return FakeLLM()
