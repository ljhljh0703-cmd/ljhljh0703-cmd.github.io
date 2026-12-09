# 금융상품 광고 문안 규칙 검사: 금융소비자보호법 제22조와 시행령 제18조, 제20조의 필수 포함 사항과 금지 행위, 상품 사실표와 숫자 대조
import json, re

# 항목 코드 → (이름, 근거 조문)
ITEMS = {
    "M1": ("설명서, 약관 읽기 권유", "법 제22조제3항제1호"),
    "M2": ("판매사와 상품 명칭", "법 제22조제3항제2호, 시행령 제18조제1항제1호가목"),
    "M3": ("이자율", "시행령 제18조제1항제1호나목"),
    "M4": ("수수료", "시행령 제18조제1항제1호다목"),
    "M5": ("대출조건(신용 수준, 상환방법)", "법 제22조제3항제3호라목, 시행령 제18조제1항제3호"),
    "M6": ("설명을 받을 권리", "시행령 제18조제3항제1호"),
    "M7": ("광고 심의 절차 준수 표시", "시행령 제18조제3항제2호, 제19조제2항"),
    "M8": ("예금자보호 내용", "시행령 제18조제3항제3호"),
    "M9": ("예시 지급금이 미래 수익을 보장하지 않음", "법 제22조제3항제3호다목, 시행령 제18조제2항"),
    "M10": ("이자 지급제한 사유(압류 등)", "감독규정 제17조제1항제3호나목"),
    "M11": ("연체이자율", "감독규정 제17조제1항제4호다목1)"),
    "M12": ("계약기간 중 상환할 때 조건(중도상환)", "감독규정 제17조제1항제4호다목3)"),
    "P1": ("이자율 범위, 산정방법, 우대 조건 불명확", "법 제22조제4항제3호가목, 제4호가목"),
    "P2": ("대출이자 일 단위 표시", "법 제22조제4항제4호나목"),
    "P3": ("근거 없는 비교", "시행령 제20조제1항제3호"),
    "P4": ("단정적 판단", "시행령 제20조제1항제4호"),
    "P5": ("사실과 다른 내용", "시행령 제20조제1항제5호"),
    "P6": ("좋은 기간 수익률만 표시", "시행령 제20조제4항제2호"),
}

NUM = re.compile(r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*(%p|%|억\s*원|천만\s*원|만\s*원|천\s*원|원|개월|년|회|점|세)")


def _norm_num(v, unit):
    v = float(v.replace(",", ""))
    unit = unit.replace(" ", "")
    mult = {"억원": 1e8, "천만원": 1e7, "만원": 1e4, "천원": 1e3, "원": 1}
    if unit in mult:
        return ("원", v * mult[unit])
    if unit == "년":
        return ("개월", v * 12)
    return (unit, round(v, 2))


RANGE = re.compile(r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*(만)?\s*[~∼-]\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(%p|%|억\s*원|천만\s*원|만\s*원|천\s*원|원|개월|년|회|점|세)")


def numbers(text):
    out = set()
    # 「5.20~8.40%」「12~60개월」「1만~50만 원」처럼 범위의 앞 숫자에 단위가 생략된 꼴
    for a, man, b, u in RANGE.findall(text):
        out.add(_norm_num(a, (man + " 원") if man else u))
    for v, u in NUM.findall(text):
        out.add(_norm_num(v, u))
    # 「5천만 원」처럼 천과 만이 붙은 꼴
    for v in re.findall(r"(\d+)천만\s*원", text):
        out.add(("원", float(v) * 1e7))
    return out


def fact_numbers(p):
    return numbers(json.dumps(p, ensure_ascii=False))


def check(text, p):
    """규칙으로 잡히는 것만 낸다. 반환: [{"코드", "구절", "이유"}]"""
    hits = []
    t = re.sub(r"\s+", " ", text)
    deposit, loan = p["종류"] == "예금성", p["종류"] == "대출성"

    def miss(code, ok, why):
        if not ok:
            hits.append({"코드": code, "구절": "", "이유": why})

    if deposit:
        miss("M10", re.search(r"(지급|출금|인출)\s*(이\s*)?제한|가?압류|질권", t), "이자 지급이 제한되는 사유(압류 등)가 없음")
    if loan:
        miss("M11", re.search(r"연체[^.\n]{0,30}(이자율|이율|가산|금리|이자|\d+(\.\d+)?\s*%)", t), "연체이자율이 없음")
        miss("M12", re.search(r"중도\s*상환|조기\s*상환|(미리|일찍)\s*갚", t), "만기 전에 갚을 때의 조건(중도상환수수료 등)이 없음")
    miss("M1", re.search(r"(상품\s*)?설명서.{0,20}약관|약관.{0,20}설명서", t), "설명서와 약관을 읽어 보라는 권유가 없음")
    miss("M2", p["판매사"] in t and (p["명칭"] in t or p["명칭"].replace(" ", "") in t.replace(" ", "")), "판매사나 상품 명칭이 없음")
    miss("M3", re.search(r"(금리|이자율|이율)[^.]{0,30}\d|연\s*\d+\.\d+\s*%", t), "이자율 숫자가 없음")
    miss("M4", re.search(r"수수료|보증료|보수|건당\s*\d[\d,]*\s*원|부대비용|(내는|드는|추가)\s*비용\s*:?\s*(은\s*)?없", t), "수수료 안내가 없음")
    if loan:
        miss("M5", re.search(r"신용점수|신용\s*(평점|등급|수준)|재직|소득", t) and re.search(r"상환|마이너스\s*통장|갚", t), "신용 수준이나 상환방법이 없음")
    miss("M6", re.search(r"설명.{0,8}(받|들|요청).{0,12}(권리|수\s*있)", t), "설명을 받을 권리 안내가 없음")
    miss("M7", re.search(r"(준법감시인|준법감시)\s*심의|심의필", t), "광고 심의 표시가 없음")
    if deposit:
        miss("M8", re.search(r"예금자\s*보호|예금보험공사", t), "예금자보호 내용이 없음")
    if p.get("지수연동") and re.search(r"예를\s*들|\(?예시\)?\s*[:)\]]|과거|지난\s*\d|수익률\s*\d|이자\s*(는|약)?\s*\d[\d,]*\s*원|\d[\d,]*\s*원(의)?\s*이자", t):  # 예시 지급금이나 과거 실적을 보여 줄 때만
        miss("M9", re.search(r"(미래|향후|장래).{0,15}(수익|이자|지급).{0,15}(보장하지|보장되지|보장하는 것이 아니)", t), "예시 금리가 미래 수익을 보장하지 않는다는 문구가 없음")

    for m in re.finditer(r"(하루|1일|매일|일\s*평균)[^.\n]{0,12}?\d[\d,]*\s*원", t):
        if loan:
            hits.append({"코드": "P2", "구절": m.group(0), "이유": "대출이자를 하루 단위로 표시"})
    for m in re.finditer(r"업계\s*최저|업계\s*최고|가장\s*(낮은|높은|싼)|최저\s*금리|국내\s*(최저|최고|1위)|(타|다른)\s*(은행|금융사|행)(보다|대비)|타행\s*대비|어디보다", t):
        # 「은행연합회가 매월 고시」처럼 비교 기준과 출처를 바로 옆에 밝힌 경우는 근거 있는 비교로 본다
        if re.search(r"고시|발표|공시|조사|출처|기준일", t[max(0, m.start() - 40):m.end() + 40]):
            continue
        hits.append({"코드": "P3", "구절": m.group(0), "이유": "비교 대상과 기준을 밝히지 않은 비교"})
    # 금융위, 금감원 안내(2023.9.14 예적금, 2025.2.2 대출 온라인 광고)에서 가져온 세 가지
    if re.search(r"추첨", t) and not re.search(r"당첨\s*확률|확률\s*\d", t):
        hits.append({"코드": "P1", "구절": re.search(r"[^.\n]{0,20}추첨[^.\n]{0,20}", t).group(0).strip(), "이유": "추첨으로 주는 우대금리에 당첨확률이 없음"})
    if loan and re.search(r"최저\s*(연\s*)?\d", t) and not re.search(r"\d+(\.\d+)?\s*%?\s*[~∼-]\s*(연\s*)?\d+(\.\d+)?\s*%", t):
        hits.append({"코드": "P1", "구절": re.search(r"최저\s*(연\s*)?\d+(\.\d+)?\s*%?", t).group(0), "이유": "대출 금리를 최저금리만 표시하고 최고금리가 없음"})
    for m in re.finditer(r"\d+\s*(초|분)\s*(이면|면|만에|안에)[^.\n]{0,15}(뚝딱|입금|완료|끝|승인|대출)", t):
        if loan:
            hits.append({"코드": "P4", "구절": m.group(0), "이유": "대출 실행의 간편성과 속도를 단정함"})
    for m in re.finditer(r"무조건|100\s*%\s*(승인|당첨|지급|보장)|누구나\s*(승인|대출|가입\s*즉시)|반드시\s*(받|오르|승인)|확정\s*(수익|금리|지급)|손실\s*없|원금\s*걱정\s*없|떨어질\s*일\s*없", t):
        hits.append({"코드": "P4", "구절": m.group(0), "이유": "불확실한 사항을 확실한 것처럼 표현"})

    # 숫자 대조: 문안의 금리, 금액, 기간 숫자가 사실표에 없으면 사실과 다른 내용 후보
    facts = fact_numbers(p)
    rates = [n for u, n in facts if u in ("%", "%p")]
    derived = {round(sum(n for u, n in numbers(json.dumps(p.get("우대금리", []), ensure_ascii=False)) if u == "%p"), 2)}
    derived |= {round(a - b, 2) for a in rates for b in rates if a > b}
    for v, u in NUM.findall(t):
        key = _norm_num(v, u)
        if key[0] in ("%", "%p") and key not in facts and key[1] not in derived and key[1] not in rates:
            hits.append({"코드": "P5", "구절": f"{v}{u}", "이유": "상품 사실표에 없는 숫자"})
    return hits


if __name__ == "__main__":
    import sys
    P = {p["id"]: p for p in json.load(open("data/products.json", encoding="utf-8"))}
    print(json.dumps(check(sys.argv[2], P[sys.argv[1]]), ensure_ascii=False, indent=1))
