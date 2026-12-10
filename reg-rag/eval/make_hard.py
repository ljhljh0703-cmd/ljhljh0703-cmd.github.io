# 어려운 세트: 시행일 경계, 범위 밖 날짜, 계산, 여러 표를 건너 찾기, 비고 예외, 영어.
import json
Y, B, S = "009402", "002643", "002303"
Q = []
def q(cat, text, gold, cite, asof=None, lang="ko", calc=False):
    gold = [g if isinstance(g, list) else [g] for g in gold]
    cite = cite if isinstance(cite[0], (list, tuple)) else [cite]
    Q.append({"cat": cat, "lang": lang, "q": text, "gold": gold, "terms": [], "cite": [list(c) for c in cite], "asof": asof, "abstain": False, "calc": calc})
def a(text, cat, lang="ko", asof=None):
    Q.append({"cat": cat, "lang": lang, "q": text, "gold": [], "terms": [], "cite": [], "asof": asof, "abstain": True, "calc": False})

q("boundary", "2025년 2월 11일 기준으로 배우자가 출산하면 경조사 휴가는 며칠인가?", [20], (B, "별표 2"), asof="20250211")
q("boundary", "2025년 2월 10일 기준으로 배우자가 출산하면 경조사 휴가는 며칠이었나?", [10], (B, "별표 2"), asof="20250210")
q("boundary", "2024년 7월 1일 기준으로 본인 형제자매가 사망하면 경조사 휴가는 며칠이었나?", [1], (B, "별표 2"), asof="20240701")
q("boundary", "2024년 7월 2일 기준으로 본인 형제자매가 사망하면 경조사 휴가는 며칠인가?", [3], (B, "별표 2"), asof="20240702")
q("boundary", "2026년 1월 1일 기준으로 정액급식비는 월 얼마였나?", [140000], (S, "제18조"), asof="20260101")
q("boundary", "2026년 1월 2일 기준으로 정액급식비는 월 얼마인가?", [160000], (S, "제18조"), asof="20260102")
q("boundary", "2025년 1월 2일 기준으로 가족수당 둘째 자녀 월액은 얼마였나?", [70000], (S, "별표 5"), asof="20250102")
q("boundary", "2025년 1월 3일 기준으로 가족수당 둘째 자녀 월액은 얼마인가?", [80000], (S, "별표 5"), asof="20250103")
a("2022년 12월 기준으로 배우자가 출산하면 경조사 휴가는 며칠이었나?", "range", asof="20221201")
a("2022년 6월 기준으로 정액급식비는 월 얼마였나?", "range", asof="20220601")

q("calc", "근무연수 22년인 일반 공무원이 매월 받는 정근수당 가산금은 추가 가산금까지 합하면 얼마인가?", [110000], (S, "별표 2"), calc=True)
q("calc", "근무연수 27년인 일반 공무원이 매월 받는 정근수당 가산금은 추가 가산금까지 합하면 얼마인가?", [130000], (S, "별표 2"), calc=True)
q("calc", "배우자와 자녀 셋을 부양하는 국가공무원(재외공무원 아님)의 가족수당은 월 합계 얼마인가?", [290000], (S, "별표 5"), calc=True)
q("calc", "2024년 12월 기준으로 배우자와 자녀 셋을 부양하는 국가공무원의 가족수당은 월 합계 얼마였나?", [250000], (S, "별표 5"), asof="20241201", calc=True)
q("calc", "별표 1 제2호 공무원이 서울로 2박 3일 국내 출장을 가면 일비, 식비, 숙박비 상한을 모두 더한 최대 금액은?", [350000], (Y, "별표 2"), calc=True)
q("calc", "반일 연가를 5번 쓰고, 질병이 아닌 사유로 지각한 시간이 누계 16시간이면 연가에서 모두 며칠이 빠지나?", [4.5], [(B, "제16조"), (B, "제17조")], calc=True)
q("calc", "월봉급액이 300만원인 공무원의 명절휴가비 1회분은 얼마인가?", [1800000], (S, "제18조의3"), calc=True)
q("calc", "월봉급액이 300만원인 대우공무원(필수실무관 아님)의 대우공무원수당은 월 얼마인가?", [123000], (S, "제6조의2"), calc=True)
q("calc", "6월 30일 현재 월봉급액이 300만원이고 연가 잔여일수가 12일인 공무원의 6월 30일 기준 연가보상비는 얼마인가?", [430000], (S, "제18조의5"), calc=True)
q("calc", "재직기간 2년 6개월이고 지난해 병가를 쓰지 않았으며 결근, 휴직, 정직 등도 없던 공무원의 올해 연가 일수는?", [16], (B, "제15조"), calc=True)
q("calc", "미성년 자녀 2명을 둔 공무원(장애인 자녀 없음, 한부모 아님)의 가족돌봄휴가 중 유급으로 쓸 수 있는 일수는 연 며칠인가?", [3], (B, "제20조"), calc=True)
q("calc", "국내 출장으로 한 곳에 20일 머물면 도착 다음 날부터 15일을 넘긴 날의 일비는 정액의 얼마를 빼고 주나?", [[0.1, 10]], (Y, "제17조"))
q("calc", "시간외근무수당 30만원을 부정 수령해 적발되면 부정 수령액에 더해 추가로 징수하는 금액은 얼마인가?", [1500000], (S, "제15조"), calc=True)

q("multihop", "4급 공무원이 런던으로 국외 출장을 가면 숙박비 상한은 1박에 몇 달러인가?", [176], (Y, "별표 4"))
q("multihop", "5급 공무원이 베이징으로 국외 출장을 가면 식비는 1일 몇 달러인가?", [59], (Y, "별표 4"))
q("multihop", "별표 1 제2호에 해당하는 공무원이 멕시코로 국외 출장을 가면 숙박비 상한은 1박에 몇 달러인가?", [137], (Y, "별표 4"))
q("multihop", "별표 1 제1호라목에 해당하는 공무원이 파리로 국외 출장을 가면 숙박비 상한은 1박에 몇 달러인가?", [223], (Y, "별표 4"))
q("multihop", "별표 1 제1호나목에 해당하는 공무원이 도쿄로 국외 출장을 가면 식비는 1일 몇 달러인가?", [160], (Y, "별표 4"))

q("exception", "공적 항공마일리지를 써서 항공운임을 아낀 공무원은 일비를 몇 퍼센트 더 받나?", [50], [(Y, "별표 2"), (Y, "별표 4")])
q("exception", "임신 중인 공무원이 출산 전에 출산휴가를 나누어 쓸 수 있는 사유 중 연령 기준은 몇 세 이상인가?", [40], (B, "제20조"))
q("exception", "인사혁신처장이 정하는 미숙아를 출산한 경우 출산휴가는 며칠인가?", [100], (B, "제20조"))
q("exception", "한 아이를 임신한 공무원이 출산 전에 출산휴가를 나누어 쓸 때 최장 며칠까지 쓸 수 있나?", [44], (B, "제20조"))

q("calc", "As of February 10, 2025, how many days of leave were granted when an official's spouse gave birth to one child?", [10], (B, "별표 2"), asof="20250210", lang="en")
q("calc", "What is the total monthly family allowance for a national public official supporting a spouse and three children?", [290000], (S, "별표 5"), lang="en", calc=True)
q("multihop", "A grade 4 official goes on an overseas trip to London. What is the nightly lodging cap in US dollars?", [176], (Y, "별표 4"), lang="en")
q("calc", "For an official whose monthly base pay is 3,000,000 won, how much is one holiday bonus payment?", [1800000], (S, "제18조의3"), lang="en", calc=True)
q("calc", "An official (not military) with 22 years of service: what is the monthly 정근수당 add-on including the extra add-on?", [110000], (S, "별표 2"), lang="en", calc=True)

a("공무원이 뉴욕으로 국외 출장을 가면 택시비는 하루 몇 달러까지 지급하나?", "absent")
a("2023년 1월 1일 기준으로 근무연수 22년인 공무원의 정근수당 가산금은 얼마였나?", "range", asof="20230101")

for i, x in enumerate(Q): x["id"] = f"H{i + 1:03d}"
json.dump(Q, open("eval/questions_hard.json", "w"), ensure_ascii=False, indent=1)
import collections; print(len(Q), collections.Counter(x["cat"] for x in Q))
