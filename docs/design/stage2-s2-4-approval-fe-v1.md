# S2-4 F6 승인 카드 FE (Approval Card) V1

## 흐름
```
질문 → /chat/stream ── approval_request(block) ──▶ ApprovalCard(승인 대기) ── done
사용자 [승인/거절] ─▶ POST /approvals/{id} ─▶ 새 SSE(새 답변 메시지) ─▶ live 목록에 추가
```

## 변경 표
| 파일 | 내용 | 프론트 비유 |
|---|---|---|
| types/blocks.ts, events.ts | ApprovalBlock, approval_request 이벤트 | discriminated union에 케이스 추가 |
| lib/api.ts decideApproval | POST /approvals/{id}, Response 그대로 반환 | fetch 래퍼 |
| hooks/useChatStream | decide(), decisions 상태, approval_request 처리 | reducer에 action 추가 |
| components/blocks/ApprovalCard | 승인/거절 버튼, 처리 후 상태 표시 | 확인 다이얼로그 카드 |
| mock-api/approvals/[id] + "메일" 시나리오 | 가짜 서버 재현 | MSW 핸들러 |

## 결정
- 카드 상태는 서버 block.status + 이번 세션 decisions(override)로 계산 → 새로고침해도 서버 값, 방금 누른 건 즉시 반영.
- 다른 답변이 진행 중이면 버튼 잠금(앱 전체 동시 답변 1개 규칙).
- 승인 후 오류(409 등)는 retry 불가(같은 요청이라 의미 없음).
- 승인 후 답변은 새 assistant 메시지로 live에 추가(S2-3 설계와 동일).
