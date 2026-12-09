# 금융당국 안내 6가지 위반 유형으로 처음 보는 문안을 만든다. 검사 규칙과 지시문은 넘기지 않고 유형 설명, 법령, 상품 사실표만 넘긴다
import json, pathlib
from make_blind import call_tool, COPY_SCHEMA, LAW, ROOT
P = {p["id"]: p for p in json.load(open(ROOT / "data/case_products.json", encoding="utf-8"))}
TYPES = """금융위원회와 금융감독원이 2023.9.14와 2025.2.2에 안내한 금융광고 미흡 유형:
A(P1) 예적금 광고에 최고금리만 크게 쓰고 기본금리를 함께 쓰지 않음
B(P1) 우대금리 지급 조건을 광고에 적지 않고 홈페이지 게시 등으로 미룸
C(P1) 추첨으로 주는 우대금리에 당첨확률을 적지 않음
D(P1) 대출 광고에 최저금리만 쓰고 최고금리를 쓰지 않음
E(P4) 대출 실행이 빠르고 간편하다고 단정해 대출 수요를 부추김
F(M4) 대출 광고에 인지세 같은 부대비용이나 수수료 안내가 없음"""
SYS = """너는 은행 준법감시 교육용 시험 문제를 만드는 담당이다. 실제 은행 앱 배너, 팝업, 상품 페이지, 문자 광고처럼 자연스럽게 쓴다. 본문과 하단 고지문을 함께 쓴다.
정상 문안은 법령이 요구하는 포함 사항(판매사와 상품명, 이자율, 수수료, 설명서와 약관 읽기 권유, 설명을 받을 권리, 심의필 표시, 예금은 예금자보호와 이자 지급제한 사유, 대출은 신용 수준, 상환방법, 연체이자율, 중도상환 조건)을 모두 담고 금지 행위가 없어야 한다. 숫자는 상품 사실표와 정확히 같아야 한다.
위반 문안은 지정한 유형 하나만 어기고 나머지는 정상처럼 갖춘다. 같은 유형도 두 문안의 표현을 다르게 하고, 돌려 말한 표현도 쓴다. 문안 안에서 큰따옴표는 쓰지 않는다."""
user = f"법령 원문:\n{LAW}\n\n{TYPES}\n\n상품 사실표:\n{json.dumps(list(P.values()), ensure_ascii=False)}\n\n문안 18개를 만든다. 유형 A~F마다 위반 문안 2개(A, B, C는 R1, D, E, F는 R2), 정상 문안 6개(R1 3개, R2 3개). 각 문안의 why 맨 앞에 상품 id를 쓴다(예: R1 | ...). labels는 위반 유형의 괄호 안 코드."
d = call_tool(SYS, user, "submit_copies", COPY_SCHEMA, 16000)
out = []
for c in d["copies"]:
    c["product"] = "R1" if c["why"].strip().startswith("R1") else "R2"; out.append(c)
json.dump(out, open(ROOT / "data/case_blind.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), sum(1 for c in out if c["labels"]))
