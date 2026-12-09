# 은행 광고 심의 도구

은행 예금, 대출 광고 문안을 금융소비자보호법 제22조, 시행령 제18조와 제20조, 금융소비자 보호에 관한 감독규정 제17조~제19조에 대조해 걸린 곳을 짚는다. 고친 문안과 고객용 쉬운 설명을 만들어 준법감시인 심의에 올린다. 배너 그림은 불이익 글의 글자 크기와 색 대비를 픽셀로 잰다.

- 시연 화면: https://ljhljh0703-cmd.github.io/bank-ad-review/
- 평가 기록: [EVAL.md](EVAL.md)

## 흐름 (LangGraph)

```
상품 종류 나누기 ─ 투자성 → 자본시장법 광고 담당으로 넘김
      │ 예금성, 대출성
문안 검수 ── 걸림 → 수정안 → 문안 검수 (두 번까지)
      │
쉬운 설명 작성 → 숫자, 빠진 항목, 유리하게 바꾼 문장 검사 (세 번까지)
      │
준법감시 심의 (멈춤) ─ 반려 → 반려 사유를 붙여 수정안부터 다시
      │ 승인
심의필 번호 부여
```

- 문안 검수: 포함 항목 12개(M1~M12, 감독규정 제17조 3개 포함)와 금지 항목 6개(P1~P6). 규칙 검사와 판정 모델(Claude Sonnet)을 합친다. 판정 모델의 인용이 문안에 그대로 없으면 버린다.
- 쉬운 설명: 상품 사실표에서만 쓴다. 숫자는 사실표와 대조하고, 시행령 제13조가 설명하라는 항목(금리, 해지, 지급시기, 예금자보호, 수수료, 신용 영향, 연체 등)이 빠지면 다시 쓴다.
- 심의: 준법감시인 역할만 승인할 수 있다. 작성자는 자기 문안을 승인하지 못한다. 멈춘 상태는 SQLite에 두어 서버를 다시 켜도 이어진다.
- 감사 기록: 단계마다 한 줄. 줄마다 앞 줄의 해시를 이어 붙여, 중간 줄을 고치거나 지우면 `audit.verify()`에서 드러난다.

## 파일

| 파일 | 하는 일 |
|---|---|
| src/check_rules.py | 규칙 검사, 상품 사실표와 숫자 대조 |
| src/engine.py | 판정 모델, 쉬운 설명 작성과 검사 |
| src/pipeline.py | LangGraph 흐름, 심의 대기와 승인, 반려 |
| src/audit.py | 해시로 이은 감사 기록, 권한 확인 |
| src/make_blind.py | 시험 문안 만들기(검사 규칙을 넘기지 않는 별도 호출) |
| src/score.py, run_copies.py, run_easy.py, flow_eval.py, audit_fix.py | 채점과 재검토 |
| src/extract_real.py | 실제 상품설명서 PDF에서 사실표 뽑기(칸마다 원문 구절, 숫자 대조) |
| src/run_cases.py, make_cases_blind.py, data/case_*.json | 금융당국이 지적한 유형으로 만든 문안 시험 |
| src/image_check.py | 광고 그림 판정: 글 읽기는 판정 모델, 글자 높이와 색 대비는 픽셀로 잼(감독규정 제18조) |
| src/real_capture_eval.py, src/real_capture_score.py | 실제 은행 화면 캡처 시험: 화면 코드의 글자 크기와 색을 정답으로 두고 측정값과 판정을 채점 |
| src/run_banners.py, rescore_banners.py, gen_banners.py | 정답을 아는 시험 배너 만들기와 채점 |
| src/run_real.py | 실제 문서 시험: 쉬운 설명, 상품 안내 화면 심의 |
| src/data/law/ | 법제처 Open API로 받은 조문 원문 |
| src/data/products.json | 상품 사실표(예금 5, 대출 5, 투자 2) |

## 실행

```
pip install langgraph langgraph-checkpoint-sqlite
export ANTHROPIC_API_KEY=...
cd src
python3 run_copies.py data/blind_copies.json 합침 결과.json
python3 flow_eval.py data/blind2_copies.json 흐름.json
```

데이터: 금융소비자 보호에 관한 법률(2026-01-02 시행), 같은 법 시행령(2026-04-28 시행), 감독규정(2026-10-02 시행), 법제처 Open API. 시험 상품과 광고 문안은 가상이다. 실제 문서 시험은 은행과 국방부가 공개한 상품설명서 16개, 하나은행 상품 안내 화면 4개, 하나은행과 토스뱅크 화면 캡처 12장으로 했다(원문은 저장소에 두지 않음).
