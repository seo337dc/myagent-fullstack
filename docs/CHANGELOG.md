# 변경 기록

## 2026-12-10
- prompts/dev-prompt-v1: Next.js 단일 구조 (폐기)
- prompts/dev-prompt-v2: Next.js + FastAPI 분리, MVP 축소 — 현재 기준
- design/step1-structure-v1: 모노레포 폴더 구조와 모듈 설명
- product/feature-map-v1: Hark 클론 기능 정의서(F1~F12), MVP = 단일 스레드+자동 메모리+도구 호출+리치 블록
- product/feature-spec-v1: 다이어그램 포함 기능 명세서 (Page로도 제작)
- product/functional-spec-v1: 표 형식 기능 명세 (MVP 세부 ID, 예외, 우선순위, 화면 목록)
- design/flowcharts-v1: FC1 메시지 처리, FC2 기억 추출, FC3 승인, FC4 화면 이동
- design/wireframes-v1: S1 메인 채팅, S2 기억, S3 승인 카드, S4 설정, S5 예약 작업
- design/step1-structure-v2: 단일 스레드, 블록 렌더러, SSE 이벤트 6종, services/repositories 레이어, OpenAPI 타입 생성, 2단계 자리 표시
- design/step2-db-schema-v1: ERD, 5개 테이블(users, conversations, messages, tool_calls, memories), 인덱스·제약, 주요 쿼리, 2단계 테이블 자리
- Page v1.2: DB 스키마(ERD) 섹션 추가
- design/step2-db-schema-v1.dbml: dbdiagram.io용 DBML (MVP 5개 테이블)
- design/step3-api-spec-v1: API 명세 (A1~A7, SSE 6종 상세, 오류 코드, 블록 스키마, 2단계 자리)
- Page v1.3: API 명세 섹션 추가 (엔드포인트, 시퀀스 SVG, SSE, 오류)
- apps/web: Step 4-1 S1 채팅 UI 코드 (Next.js 15, mock-api로 A2·A3·A4 흉내, next build 통과)
