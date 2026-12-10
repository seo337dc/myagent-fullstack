# apps/web — S1 메인 채팅 (Step 4-1)

## 실행
```
pnpm install
pnpm dev        # http://localhost:3000
```
`NEXT_PUBLIC_API_URL`이 비어 있으면 Next 안의 가짜 서버(`/mock-api`)를 씁니다.
FastAPI가 생기면 `.env.local`에 `NEXT_PUBLIC_API_URL=http://localhost:8000/api`만 넣으면 됩니다.

## 가짜 서버로 해볼 문장
| 문장에 포함 | 보이는 것 |
|---|---|
| 날씨 | 진행 카드(웹 검색) → 텍스트 → 표 |
| 요약 | 진행 카드(페이지 읽기) → 텍스트 → 요약 카드 |
| 기억 | 진행 카드(기억 저장) → 텍스트 |
| 실패 | 진행 카드 실패 표시 → 대체 답변 |
| 에러 | 답변 도중 error 이벤트 → 다시 시도 버튼 |
| 그 외 | 안내 텍스트 |
답변 중 ■ 버튼 = 중단(A4). 위로 스크롤 = 이전 대화 더보기(A2 커서).
