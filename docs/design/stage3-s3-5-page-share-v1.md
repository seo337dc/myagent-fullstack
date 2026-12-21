# S3-5 페이지 공개/비공개 공유 토글 (F12 후속) v1

## 흐름
```
/p/[id] 토글 ──PATCH /api/pages/{id} {is_public}──▶ PageService.set_public ──▶ pages.is_public
공유 링크  GET /api/pages/{id}/html ── 공개? ── yes ─▶ 200 (CSP sandbox)
                                       └─ no ──▶ 404 (존재 자체를 숨김)
```

## 만든 것
| 영역 | 내용 |
|---|---|
| DB | Alembic 0008: `pages.is_public boolean not null default false` (up/down 확인) |
| BE | `PageUpdate`, `PATCH /api/pages/{id}`, repo `set_public`(InMemory/Postgres), `/html` 비공개면 404 |
| FE | /p/[id] 상단 공개 체크박스 + "공유 링크 복사", mock-api PATCH, `useSetPagePublic` |
| 테스트 | test_pages 확장(기본 비공개 404 → 공개 200 → 다시 비공개 404, 잘못된 id 404, 빈 body 422). pytest 142 통과(메모리+Postgres) |

## 결정
- 기본값은 **비공개**: 안전한 쪽이 기본. 이미 만든 페이지도 0008 적용 후 비공개가 되므로, 공유하려면 토글을 켜야 함.
- 비공개 `/html`은 403이 아니라 **404**: 페이지 존재 여부를 노출하지 않음.
- 앱 내 보기(`GET /api/pages/{id}`, /p/[id])는 1인용·로그인 없음이라 공개 여부와 무관하게 열림. 토글은 외부 공유 링크에만 영향.

## 프론트엔드 비유
Google Docs의 "링크가 있는 모든 사용자" 스위치와 같아요. 스위치를 끄면 링크는 그대로지만 열면 404.
