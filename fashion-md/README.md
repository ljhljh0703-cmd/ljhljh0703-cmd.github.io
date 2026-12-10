# 여성복 시즌 기획 에이전트

<!-- 여성복 MD 시즌 기획(구색, 수량, 색, 소재)을 돕는 그래프 기반 에이전트의 구성과 실행 방법 -->

과거 판매 그래프를 조회해 다음 시즌 기획 초안을 쓰고, 초안의 숫자마다 조회 결과 한 칸을 근거로 붙이는 에이전트입니다. 시즌이 끝나면 기획과 실제를 대조해 교훈을 쓰고, 그 교훈이 다음 시즌 그래프에 들어갑니다.

시연 화면: https://ljhljh0703-cmd.github.io/fashion-md/

## 구성

| 부분 | 파일 | 하는 일 |
|---|---|---|
| 판매 표 | `src/prep.py`, `src/facts.py` | H&M 공개 거래에서 여성복 21개 품목을 뽑아 상품×월 판매로 줄임(DuckDB) |
| 그래프 | `src/graph.py` | 기준 시점까지의 판매만으로 Neo4j 그래프를 새로 지음. 원본형(v1)과 재설계형(v2) |
| 도구 서버 | `src/mcp_server.py` | MCP 서버. 읽기 전용 Cypher 조회에 번호(Qn)를 붙여 근거로 남기고, 기획안을 받아 대조 |
| 에이전트 | `src/agent.py` | Claude가 MCP 도구로 그래프를 조회해 품목 21개 기획안을 제출 |
| 근거 대조기 | `src/verify.py` | 모델 없이 규칙으로 근거 번호, 값, 품목 줄, 배율 범위, 비중 합, 설명 속 숫자를 대조 |
| 교훈 고리 | `src/loop.py` | 기획과 실제 대조표 → 판정 모델이 교훈 작성 → 효과 없던 교훈과 뒤집힌 교훈은 내림 |
| 측정 | `src/backtest.py`, `src/score.py`, `src/qa.py`, `src/mutate.py` | 세 시즌 다시 기획, MD 질문 24개, 대조기 오류 심기 |
| HTTP 창구 | `src/api.py` | FastAPI. 기획 실행, 실행 기록, 근거 한 칸 풀기, 교훈 목록 |
| 사내 채팅 연결 | `deploy/open-webui.sh`, `deploy/librechat.yaml` | 같은 MCP 서버를 Open WebUI, LibreChat 도구로 연결 |

## 돌리는 법

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...            # 키는 환경 변수로만
python src/prep.py && python src/facts.py
# Neo4j 5 두 개: v2는 7687, v1은 7688
python src/backtest.py                  # 세 시즌 다시 기획과 교훈 고리
python src/qa.py                        # 질문 24개로 그래프 두 가지 비교
python src/mutate.py                    # 근거 대조기 시험
uvicorn --app-dir src api:app --port 8090
python src/mcp_server.py --mode chat --http 8765   # 사내 채팅 화면용
```

## 자료

H&M Personalized Fashion Recommendations(Kaggle) 중 여성복 21개 품목, 2018-09-20~2020-09-22 거래 1,548만 건. 비상업 연구 조건이라 원본 거래는 올리지 않고 집계와 실행 기록만 둡니다.

측정 결과와 한계는 [EVAL.md](EVAL.md)에 있습니다.
