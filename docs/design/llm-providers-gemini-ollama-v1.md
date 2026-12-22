# 무료 AI 모델 연결: Gemini · Ollama v1 (2026-12-22)

## 왜
OpenAI·Anthropic API는 카드 등록이 필요. 카드 없이 실제 모델로 테스트하려고 Gemini 무료 티어와 Ollama(로컬)를 추가.

## 구조
```
LLM_PROVIDER ─┬ openai    → OpenAIClient(base_url=OPENAI_BASE_URL or 기본)
              ├ gemini    → OpenAIClient(base_url=Gemini OpenAI 호환 주소, GEMINI_API_KEY)
              ├ ollama    → OpenAIClient(base_url=localhost:11434/v1, 키 없음, tool_choice=auto)
              ├ anthropic → AnthropicClient
              └ (키 없음) → FakeLLM
EMBEDDING_PROVIDER ─ auto: OpenAI 키 → Gemini 키 → Fake  |  ollama는 직접 지정
```
- Gemini·Ollama 모두 OpenAI 호환 API → 새 어댑터 없이 주소만 교체 (프론트 비유: axios baseURL 교체).
- tool_choice=required를 서버가 400으로 거절하면 auto로 한 번 내려가서 다시 요청, 이후 auto 유지. 글로만 답하면 루프가 text 블록으로 처리(기존 동작).

## 임베딩 차원 1536 유지 (DB 마이그레이션 없음)
| 모델 | 원래 차원 | 처리 |
|---|---|---|
| OpenAI text-embedding-3-small | 1536 (dimensions 파라미터) | 그대로 |
| Gemini gemini-embedding-001 | 3072 | 앞 1536개만 + 정규화 (MRL 모델이라 앞부분만 써도 됨) |
| Ollama nomic-embed-text | 768 | 뒤를 0으로 채움 (코사인 유사도 불변) |

⚠️ 임베딩 제공자를 바꾸면 기존 기억·스킬 벡터와 비교가 안 맞음 → /memory에서 지우거나 새 DB.

## 주의
- Gemini 무료 티어: 대화가 Google 제품 개선에 쓰일 수 있음(EEA·영국·스위스 제외), 하루 한도는 AI Studio에서 확인. 모델 이름은 AI Studio 무료 모델 목록 기준으로 .env에서 변경.
- Ollama: 작은 모델은 도구 호출(respond 블록 형식)을 자주 틀릴 수 있음 → 형식 오류 재작성 루프가 받쳐줌. 8B 이상 권장.
- MEMORY_MIN_SCORE 0.3은 OpenAI 기준값. Gemini·Ollama에서 너무 많이/적게 찾으면 조정.

## 테스트
tests/test_llm_providers.py 7개: 제공자 선택, 키 없을 때 폴백, 임베딩 auto 순서, fit_dim(0 채움 코사인 불변, 3072→1536), 호환 서버에 dimensions 안 보냄, required 거절 → auto 폴백.
