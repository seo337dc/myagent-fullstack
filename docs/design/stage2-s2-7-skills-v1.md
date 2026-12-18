# S2-7 F9 스킬 (Skills) BE+FE 설계 메모 v1

스킬(Skill) = 사용자가 가르친 "작업 방법 메모". 질문과 비슷하면 자동으로 시스템 프롬프트(system prompt)에 붙는다.
프론트 비유: 기억(memory)이 "사용자 정보 DB"라면 스킬은 "상황별 규칙 모음(조건부 미들웨어)".

## 흐름
```
사용자 질문 ──임베딩──▶ skills.embedding(이름+설명)과 코사인 유사도
   └ 켜진 스킬 중 유사도 ≥ 0.3, 상위 2개 ──▶ system prompt에 "스킬 "이름"…방법" 추가 ──▶ LLM
"이 방법 스킬로 저장해줘" ──▶ skill_save 도구 ──▶ 같은 이름이면 덮어쓰기, 아니면 새로 저장
```

## 구성
| 층 | 파일 | 역할 |
|---|---|---|
| DB | Alembic 0005 skills | name, description, content, embedding(1536), enabled |
| Repository | skill_repo / pg_skill_repo | InMemory + Postgres(pgvector 코사인) |
| Service | skill_service | CRUD, save(upsert), relevant(질문→스킬) |
| API | /api/skills GET·POST·PATCH·DELETE | 이름 중복 409 |
| 도구 | skill_save | 승인 불필요(되돌리기 쉬움) |
| FE | /skills, useSkills, SkillView/Item/Form, mock-api/skills | 켜기/끄기·수정·삭제 |

## 결정
- 임베딩 대상은 이름+설명(언제 쓰는지). 본문은 길 수 있어서 제외.
- 설정: SKILL_MIN_SCORE 0.3, SKILL_MAX 2 (환경변수로 조정).
- 같은 이름은 사용자 API에선 409, 도구에선 덮어쓰기(대화로 "수정해서 다시 저장" 가능).
- 예약 작업 실행에는 스킬을 아직 주입하지 않음(범위 밖).
- 스킬 검색 실패는 대화를 막지 않음(빈 목록으로 진행).
- 테스트 수정: test_tasks 가짜 시계를 실제 현재 시각 기준으로(고정 시각이면 시간이 지나 메시지 순서가 뒤집혀 실패).
