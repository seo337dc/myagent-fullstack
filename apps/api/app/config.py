"""환경 설정 (.env → Settings). 프론트의 process.env + zod 검증과 비슷한 역할."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_version: str = "0.1.0"
    # 쉼표로 여러 개: "http://localhost:3000,http://127.0.0.1:3000"
    cors_origins: str = "http://localhost:3000"
    # 가짜 LLM이 글자를 흘려보낼 때 간격(초). 테스트에선 0.
    fake_stream_delay: float = 0.04
    fake_tool_delay: float = 0.6
    max_agent_iterations: int = 10
    max_message_length: int = 8000
    seed_messages: bool = True
    # 비우면 메모리 저장소. 예: postgresql+asyncpg://myagent:myagent@localhost:5432/myagent
    database_url: str | None = None

    # LLM: fake | openai | anthropic | gemini | ollama  (키가 없으면 fake로 동작)
    llm_provider: str = "fake"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    # OpenAI 호환 서버로 바꿀 때만 (비우면 api.openai.com)
    openai_base_url: str | None = None

    # Gemini (Google AI Studio 무료 티어, 카드 불필요). OpenAI 호환 주소로 붙는다.
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"  # 3.8-flash는 무료 티어 하루 20회라 금방 막힘
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    gemini_embedding_model: str = "gemini-embedding-001"

    # Ollama (내 PC에서 실행, 키 없음). `ollama serve` 후 사용.
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "qwen3:8b"
    ollama_embedding_model: str = "nomic-embed-text"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-5"

    # 웹 검색: 키가 없으면 가짜 결과
    tavily_api_key: str | None = None

    # 기억 (F3)
    # 임베딩: auto | openai | gemini | ollama | fake
    # auto = OpenAI 키 → OpenAI, 없고 Gemini 키 → Gemini, 둘 다 없으면 fake (ollama는 직접 지정)
    # ⚠️ 임베딩 제공자를 바꾸면 예전 기억 벡터와 비교가 안 됨 → 새 DB로 시작 권장
    embedding_provider: str = "auto"
    embedding_model: str = "text-embedding-3-small"
    approval_ttl_hours: float = 24  # F6 승인 요청 유효 시간 (지나면 expired)
    memory_min_score: float = 0.3  # 검색 결과로 인정할 최소 유사도
    memory_dedupe_score: float = 0.9  # 이 이상 비슷하면 같은 기억으로 보고 갱신
    skill_min_score: float = 0.3  # 스킬 자동 로드 최소 유사도 (F9)
    skill_max: int = 2  # 한 질문에 붙일 스킬 최대 개수
    memory_auto_extract: bool = True  # 답변 후 자동 추출 (FC2)  # 페이지네이션 확인용 과거 메시지 34개

    # 긴 대화 요약 (F1-05): 이 글자 수를 넘으면 오래된 메시지를 요약으로 접는다 (≈ 토큰 ×2~3)
    history_char_budget: int = 12000

    # 예약 작업 (F8): 서버가 켜진 동안 tick마다 시각이 된 작업을 실행
    scheduler_enabled: bool = True
    scheduler_tick_seconds: float = 20.0

    # 브라우저 에이전트 (F10): fake(기본) | playwright(선택 설치)
    browser_driver: str = "fake"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
