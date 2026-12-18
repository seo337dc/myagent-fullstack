# S2-3 F6 승인 카드 백엔드(Backend) 설계 메모 (V1)

2026-12-18, 2단계 오토파일럿. 기준: functional-spec F6 "되돌릴 수 없는 도구는 사람이 승인(approve)해야 실행".

## 1. 흐름 (프론트 비유: `window.confirm()`을 비동기·영속(persist)으로 만든 것)

```
사용자 "a@b.co에 메일 보내줘"
   │ POST /api/chat/stream
   ▼
 에이전트 루프 ── LLM이 send_email 호출 ── requires_approval? ─예─▶ 루프 정지(PendingApproval)
                                                                   │ approvals 행 저장(status=pending, context=LLM 대화 JSON)
                                                                   ▼
   SSE: approval_request{block_index, block:{type:"approval", approval_id, details…}} → done(complete)
   (메시지에 approval 블록이 저장돼 새로고침해도 카드가 남음)

사용자 [승인] / [거절]
   │ POST /api/approvals/{id} {decision}
   ▼
 pending→approved|rejected (조건부 UPDATE → 이중 승인 불가, 409)
 승인: 도구 실행 → SSE tool_start/tool_result → 결과를 context 끝에 붙여 루프 재개 → 새 답변 메시지 스트림
 거절: "사용자가 거절했어요" 를 tool 결과로 붙여 재개 → LLM이 "보내지 않았어요" 답변
```

## 2. 결정 (Decision)

| 쟁점 | 결정 | 이유 |
|---|---|---|
| 멈춘 스트림 | 정상 종료(done complete). 재개는 새 스트림 + 새 assistant 메시지 | 연결을 붙잡고 기다리면 새로고침·탭 닫기에 취약. StreamRegistry(동시 1개)도 그대로 |
| 대화 상태 보관 | approvals.context(JSONB)에 멈춘 시점 LLM 대화 통째 | 서버 재시작에도 재개 가능. 재구성 로직 불필요 |
| 승인 카드 | `ApprovalBlock`을 `StoredBlock`(저장·화면용)에만 추가, LLM용 `Block`/respond 스펙엔 없음 | LLM이 가짜 승인 카드를 만들지 못하게 |
| 한 응답에 도구 여러 개 | 승인 필요한 호출 하나만 남기고 정지 | tool 결과 짝 안 맞는 문제 방지 |
| 이중 승인 | `UPDATE … WHERE status='pending'` rowcount 확인 | 더블클릭·재시도에도 메일 1통 |
| send_email | 가짜 발송(outbox 리스트). 실제 연동은 F7(OAuth 키 필요) | 키는 사용자만 줄 수 있음 |
| 카드 상태 | 결정 시 원래 메시지의 approval 블록 status도 갱신 | 새로고침 후 "처리됨" 표시 |

## 3. API / DB

| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | /api/approvals?status= | 목록 (context 비공개) |
| GET | /api/approvals/{id} | 단건 (404 APPROVAL_NOT_FOUND) |
| POST | /api/approvals/{id} | `{decision: approve|reject}` → SSE (409 APPROVAL_ALREADY_DECIDED / STREAM_IN_PROGRESS) |

Alembic 0003 `approvals`: id, conversation_id FK, message_id FK(cascade), tool_call_id, tool, input JSONB, summary, status(pending|approved|rejected), context JSONB, created_at, decided_at. 인덱스 (status, created_at).

## 4. 테스트
`tests/test_approvals.py` 5개 × (메모리, Postgres): 정지·카드 저장, 승인 실행, 거절 미실행, 이중 결정·404·422, 프로젝트 대화에서 재개. 전체 79개 통과.
