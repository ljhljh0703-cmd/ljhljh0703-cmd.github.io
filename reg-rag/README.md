# 공무원 규정 질의응답

공무원 여비 규정, 국가공무원 복무규정, 공무원수당 등에 관한 규정을 묻고 답한다. 2023년 이후 시행된 판 33개를 모두 넣고, 질문에 날짜가 있으면 그날 시행 중이던 판으로 답한다. 답의 숫자는 인용한 원문과 대조하고, 표에서 읽은 값은 줄과 칸까지 확인해 맞지 않으면 다시 묻거나 보류한다.

시연 화면: https://ljhljh0703-cmd.github.io/reg-rag/
측정 기록: [EVAL.md](EVAL.md)

답 모델은 Claude Haiku 5.5. 같은 단계에 K-엑사원 2.5(LG AI연구원 API)와 엑사원 4.0 1.2B(로컬)를 넣은 비교도 EVAL에 있다. K-엑사원 2.5는 어려운 세트 39문항 중 35개를 맞히고 틀린 답이 없었다.

## 단계

| 단계 | 내용 |
|---|---|
| S0 | 판마다 전체 본문을 800자씩 잘라 벡터 검색 |
| S1 | 조문, 표 단위로 자르기. 그림으로만 실린 표는 다른 판의 같은 그림 글로 채움 |
| S2 | 조각에 시행 기간을 붙이고, 질문 날짜(없으면 오늘)에 시행 중인 조각만 찾음 |
| S3 | 형태소 단어 검색(BM25)과 벡터 검색을 섞음. 외국어 질문은 찾기용으로만 한국어로 옮김 |
| S4 | 답의 숫자가 인용한 조각에 있는지 대조. 없으면 한 번 다시 묻고, 그래도 없으면 보류 |
| S5 | 계산한 답은 계산식을 받아, 식 속 숫자의 출처와 계산 결과를 검산 |
| S6 | 찾은 조각이 가리키는 별표와 같은 표의 나머지 조각을 함께 넣음 |
| S7 | 표에서 읽은 값은 놓인 줄과 칸을 함께 받아, 표를 줄과 칸으로 풀어 그 자리에 그 값이 있는지 대조 |
| S8 | 핵심 값이 조문 번호, 칸 이름, 질문 속 숫자뿐이면 다시 묻기(서비스 기본값) |

## 파일

- `rag/corpus.py` 법령 API 응답을 판별 조문, 별표로 풀고 문구가 같은 구간을 묶음
- `rag/chunk.py` 고정 길이 조각과 구조 조각(표마다 머리행 유지)
- `rag/index.py` 벡터(multilingual-e5-small)와 BM25(kiwipiepy) 색인, 시점 거르기
- `rag/answer.py` 단계 설정, 답하기, 숫자 대조, 별표 덧붙이기
- `rag/calc.py` 계산식 검산
- `rag/cells.py` 상자 문자 표를 줄과 칸으로 풀어 값 위치 대조, 핵심 값 꼴 확인
- `eval/make_questions.py`, `eval/make_hard.py` 질문 세트(정답 값과 근거 조문)
- `eval/make_extra.py` 조건 빠짐, 말투 바꿈 세트
- `eval/amend_check.py` 개정 뒤 다시 물을 질문만 골라 개정 전후로 채점
- `eval/exaone_job.py` 같은 찾기 결과로 엑사원(로컬 또는 API) 답 생성과 대조
- `eval/check_gold.py` 정답 값이 정답 판의 근거 조문에 실제로 있는지 확인
- `eval/run.py`, `eval/score.py` 실행과 채점(오답 유형 분류)
- `app/server.py` API(`/ask`, `/unit`, `/failures`, `/health`)와 실패 기록 화면
- `app/mcp_server.py` MCP 도구 `ask_regulation`, `get_unit`
- `raw/` 국가법령정보 공동활용 API 응답(판별 JSON)

## 실행

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
uvicorn app.server:app --port 8000        # 처음 켤 때 색인을 만들어 cache/에 저장
python3 eval/run.py S8                    # 기본 세트
python3 eval/run.py S8 claude-haiku-5-5 questions_hard
python3 eval/score.py results/S8_haiku.jsonl
python3 eval/amend_check.py 20240101     # 개정 뒤 다시 채점
# K-엑사원 2.5: API_BASE, API_KEY_FILE을 정하고
python3 eval/exaone_job.py build cache/items.json all S8
python3 eval/exaone_job.py run cache/items.json results/S8_k-exaone-2.5.jsonl api:k-exaone 1
```

도커:

```bash
docker build -t reg-rag .
docker run -p 8000:8000 -e ANTHROPIC_API_KEY=... -v $(pwd)/cache:/app/cache reg-rag
```
