# 무료 AI 모델 연결: Gemini · Ollama v2 (2026-12-23)

v1(8ddb76d)에 **실제 Gemini 키로 검증하며 찾은 문제 3개**를 고친 판. 구조는 v1과 같음.

## 실제 호출 결과 (gemini-3.5-flash-lite, 샌드박스)
| 확인 | 결과 |
|---|---|
| 키·모델 목록 | 정상 (75개 모델) |
| 임베딩 gemini-embedding-001 → 1536 | 정상. "커피 안 마셔" vs "카페인 피함" 0.752, vs "날씨" 0.595 |
| "안녕, 자기소개" | respond로 답변 |
| "커피 안 마셔. 기억해줘" | memory_write → 답변, /memory에 저장 |
| "내가 뭘 안 마신다고 했지?" | memory_search → "커피" 답변 |

## 고친 문제
| # | 증상 | 원인 | 수정 |
|---|---|---|---|
| 1 | 모든 대화 400 | respond 스키마의 `$defs`가 `blocks` 안에 중첩, `$ref`를 Gemini가 못 찾음 ("reference to undefined schema") | `app/llm/schema.py` `flatten_schema()`: $ref 펼침, oneOf→anyOf, const→enum, discriminator·title·default 제거. OpenAI·Gemini·Ollama 공통 적용 |
| 2 | 도구 한 번 쓴 뒤 400 | Gemini 3는 도구 호출에 `thought_signature`를 붙여 주고, 다음 요청에 그대로 돌려받아야 함 | `ToolCall.extra`에 `extra_content` 보관 → 다음 요청 assistant tool_calls에 그대로. F6 승인 대기 저장(JSONB)에도 유지 |
| 3 | 429 (하루 한도) | gemini-3.8-flash 무료 티어 **하루 20회**(프로젝트·모델별). 질문 1개에 LLM 호출 2~3회 + 기억 추출 1회 | 기본 모델을 `gemini-3.5-flash-lite`로. 한도는 모델마다 따로, 매일 태평양 자정(한국 오후 5시)에 초기화 |

프론트 비유
- 1번: 번들러가 import를 한 파일로 펼쳐 넣는 것 (받는 쪽이 모듈 해석을 못 하니까)
- 2번: 서버가 준 ETag/CSRF 토큰을 다음 요청 헤더에 그대로 돌려주는 것

## 남은 주의
- 무료 한도는 AI Studio의 Rate limit 화면에서 모델별로 확인. 막히면 GEMINI_MODEL을 다른 무료 모델로 바꾸면 한도도 따로.
- 기억 자동 추출(MEMORY_AUTO_EXTRACT)도 호출 1회를 씀. 한도가 빠듯하면 false.

## 테스트
tests/test_llm_providers.py +2개: flatten_schema(중첩 $defs 펼침), thought_signature 왕복(응답→다음 요청→승인 저장/복원).
