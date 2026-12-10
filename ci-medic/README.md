# CI 장애 대응 에이전트

<!-- CI 시험이 깨지면 원인 커밋과 함수를 찾아 고치고, 전체 시험으로 검증한 뒤 PR 본문까지 쓰는 에이전트의 구성과 실행 방법 -->

GitHub Actions에서 시험이 실패하면 시험 출력을 받아 원인 커밋과 함수를 찾고, 소스 코드를 고친 뒤 전체 시험으로 검증하고, PR 제목과 본문을 씁니다. 고치면 안 되는 장애(일시 장애, 비밀값 누락, 틀린 시험)는 재실행이나 사람 호출로 넘깁니다. 같은 도구로 한 에이전트형과 분업형(분류, 수정, 검증, 보고)을 돌려 장애 140건에서 비교했습니다.

실제 깃허브 실행 기록: https://github.com/ljhljh0703-cmd/ci-medic-demo

시연 화면: https://ljhljh0703-cmd.github.io/ci-medic/

## 구성

| 부분 | 파일 | 하는 일 |
|---|---|---|
| 장애 만들기 | `medic/make_incidents.py` | 대상 저장소 함수 16개에 한 곳씩 결함을 심어(비교, 산술, 논리 연산자, 상수, 자르기 범위) 시험이 깨지는 것만 장애로 남김 |
| 격리 작업 폴더 | `medic/workspace.py` | 장애마다 저장소 사본을 만들고 커밋 이력을 꾸밈(무해한 커밋, 숨은 버그, 결함 둘). 도구 8개와 검증이 이 안에서만 돔 |
| 에이전트 | `medic/agent.py` | 한 에이전트형, 분업형. 분업형은 분류(Haiku) → 수정(Sonnet 또는 Haiku) → 검증(전체 시험, 시험 파일 보호, 바뀐 줄 20개 이하, 실패면 되돌림 최대 3회) → 보고(Haiku) |
| 코드 찾기 | `medic/workspace.py` `search_code` | 함수, 문단 단위 BM25 |
| 어려운 세트 | `medic/hard.py` | 큰 정리 커밋에 묻힌 버그 20건, 일시 장애, 설정 오류, 비밀값 누락, 틀린 시험 각 5건 |
| 측정 | `medic/run_eval.py` | 장애 140건 × 구성 셋 |
| 판단 기준 빼고 재기 | `medic/ablate.py` | 지시문의 판단 기준 문장을 뺀 채 코드 밖 장애 20건 |
| HTTP 창구 | `medic/api.py` | FastAPI. 장애 열기, 결과 조회, GitHub `workflow_run` 웹훅(서명 확인) |
| CI 연결 | `deploy/ci-medic.yml` | 시험이 실패하면 시험 출력을 서버로 보내는 GitHub Actions. 서버 없이 같은 작업 안에서 돌리는 판은 ci-medic-demo 저장소의 `medic/ci_run.py`, `medic/act.py` |

## 돌리는 법

```bash
export ANTHROPIC_API_KEY=...
python medic/make_incidents.py      # 장애 40건
python medic/hard.py                # 어려운 세트 40건
python medic/run_eval.py            # 측정(사례별 결과는 results/)
MEDIC_REPO=/path/to/repo uvicorn --app-dir medic api:app --port 8097
```

대상 저장소는 여성복 시즌 기획 에이전트(Python 1,355줄)와 그 시험 59개입니다. 측정 결과와 한계는 [EVAL.md](EVAL.md)에 있습니다.
