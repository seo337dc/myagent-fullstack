# Windows 로컬 실행 수정 기록 (V1)

2026-12-23, 브랜치 `feat/stage3`. 수정 커밋 `7c2ca8c`(브랜치 `feat/stage3-0kqivt`)를 `feat/stage3`에 합침.

## 배경
Windows PC(Windows 11, Docker Desktop + WSL)에서 `feat/stage3`를 처음 받아 실행하다가 두 가지 문제를 발견함.

| # | 증상 | 원인 |
|---|---|---|
| 1 | API 서버가 켜지자마자 죽음. pytest도 conftest 로딩에서 실패 | `app/services/schedule.py`의 `ZoneInfo("Asia/Seoul")`. Mac·Linux는 운영체제에 시간대 데이터가 있지만 Windows에는 없어서 `ZoneInfoNotFoundError` |
| 2 | `test_list_order_by_recent_message`가 가끔 실패 (5번 중 2번) | Windows 시계 해상도가 거침(약 15ms). 프로젝트를 연달아 만들면 `updated_at`이 같아져 최신순 정렬 결과가 정해지지 않음 |

## 수정
| 파일 | 변경 |
|---|---|
| `apps/api/pyproject.toml` | `tzdata; sys_platform == 'win32'` 추가. 시간대 데이터를 담은 패키지를 Windows에서만 설치 |
| `apps/api/uv.lock` | 위 의존성에 맞춰 갱신 |
| `apps/api/app/repositories/clock.py` (새 파일) | `utcnow_monotonic()`: 직전에 준 시각보다 같거나 이르면 1µs를 더해 항상 늘어나는 시각을 돌려줌. 1µs는 Postgres `timestamptz` 해상도와 같음. 여러 요청이 동시에 불러도 되게 Lock 사용 |
| `apps/api/app/repositories/project_repo.py` | 메모리 저장소의 생성·수정·메시지 갱신 시각을 `datetime.now(UTC)` 대신 `utcnow_monotonic()`로 |
| `apps/api/app/repositories/pg_project_repo.py` | Postgres 저장소도 같은 방식으로 |
| `.claude/launch.json` (새 파일) | Claude 앱에서 API(8000)와 웹(3000) 서버를 바로 켜는 설정. 앱 코드와는 무관 |

## 결정
- `tzdata`는 Windows 조건부로만 넣음. Mac·Linux 배포 환경에는 필요 없는 패키지를 늘리지 않으려고.
- 정렬 문제는 테스트에 `sleep`을 넣는 대신 시각 자체를 단조 증가로 만듦. 테스트만 통과시키는 것이 아니라 실제 사이드바 정렬도 항상 같은 결과가 나오게 하려는 것.
- 단조 시계는 프로젝트 저장소에만 적용. 다른 테이블은 정렬이 사용자 화면 순서에 직접 영향을 주지 않아서 이번 범위에서 제외.

## 프론트엔드 비유
- 1번: 특정 브라우저에만 없는 API를 polyfill로 채우는 것.
- 2번: 리스트 key를 `Date.now()`로 만들었다가 같은 값이 나와 충돌하자 `Math.max(Date.now(), last + 1)`로 바꾸는 것.

## 검증 (Windows PC)
- 수정 브랜치 단독: pytest 151개 통과(메모리 + Postgres). 흔들리던 테스트 10번 반복 모두 통과.
- 합친 뒤 `feat/stage3`: pytest 151개 통과.
- API 서버 시작, `/health` db ok. Gemini(`gemini-3.5-flash-lite`)로 실제 대화, 기억 저장, 기억 검색 확인.

## 남은 일
- 기억 중복: 도구(memory_write)로 저장한 기억과 답변 뒤 자동 추출한 기억이 거의 같은 문장인데 따로 저장됨(유사도가 `MEMORY_DEDUPE_SCORE` 0.9 미만).
- 불필요한 도구 호출: "너는 무엇을 할 수 있어?"처럼 저장할 내용이 없는 질문에도 기억 저장 도구가 실행됨. 무료 한도를 더 쓰게 되니 프롬프트 조정 필요.
