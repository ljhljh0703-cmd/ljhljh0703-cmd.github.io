# 시험 배너 만들기: 글자 크기와 색을 정해 그린 배너와 정답(위반 여부)을 함께 만든다
import json, random, sys, pathlib
from playwright.sync_api import sync_playwright
seed = int(sys.argv[1]); n = int(sys.argv[2]); out = pathlib.Path(sys.argv[3]); out.mkdir(exist_ok=True)
R = random.Random(seed)
SIZES = [(1080, 1080), (1200, 628), (720, 360), (390, 700), (1080, 1350)]
BG = [("#ffffff", "#111111"), ("#f4f7ff", "#1b2a4a"), ("#0f2a44", "#ffffff"), ("#fff6e8", "#3b2a14"), ("#e9f7f1", "#0d3b2a"), ("#1c1c1c", "#f5f5f5")]
FONTS = ["'Noto Sans CJK KR'", "'Noto Serif CJK KR'", "'Noto Sans CJK KR'"]
DEP = dict(head=["최고 연 {mx}%", "연 최고 {mx}%", "최대 연 {mx}%"], name=["예시은행 예시 특판 적금", "예시은행 예시 정기예금", "예시은행 청년 목돈 적금"],
           sub=["12개월만 모아도 목돈", "지금 가입하면 우대금리까지", "매달 차곡차곡, 만기에 한 번에"],
           bad=["기본 연 {base}% (세전, 12개월)", "우대금리 연 {pref}%p: 급여이체 3개월 이상 시", "중도해지 시 연 0.10% 적용", "이자는 만기에 한 번에 지급(단리)", "예금자보호법에 따라 1인당 1억 원까지 보호", "압류 등이 등록되면 원금과 이자 지급이 제한될 수 있음"])
LOAN = dict(head=["최저 연 {lo}%부터", "연 {lo}~{hi}%", "한도 최대 1억 원"], name=["예시은행 예시 신용대출", "예시은행 예시 비상금대출", "예시은행 예시 전세자금대출"],
            sub=["앱에서 한도부터 확인", "직장인이라면 지금 조회", "필요할 때 꺼내 쓰는"],
            bad=["금리 연 {lo}~{hi}% = 기준금리 연 2.80% + 가산금리", "최고 연 {hi}% (신용점수에 따라 결정)", "중도상환수수료 대출금의 0.6%, 3년 경과 후 면제", "연체이자율 약정금리 + 연 3%, 최고 연 15%", "인지세 5천만 원 초과 시 고객과 은행이 절반씩 부담", "대출 시 신용점수가 낮아질 수 있음"])
LEGAL = ["계약 전 상품설명서와 약관을 읽어 보시기 바랍니다.", "금융소비자는 설명을 받을 권리가 있습니다.", "예시은행 준법감시인 심의필 제2026-0001호"]

def lum(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + 0.05) / (lb + 0.05)

def mix(fg, bg, t):  # fg 쪽으로 t만큼
    f = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]; g = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(g[k] + (f[k] - g[k]) * t):02x}" for k in range(3))

items = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    for k in range(n):
        W, H = R.choice(SIZES); bg, fg = R.choice(BG); font = R.choice(FONTS)
        kind = R.choice(["예금", "대출"]); P = DEP if kind == "예금" else LOAN
        v = dict(mx=R.choice(["4.50", "5.00", "6.00", "11.00"]), base=R.choice(["1.00", "2.00", "3.00"]), pref=R.choice(["0.50", "1.00", "2.00"]), lo=R.choice(["3.50", "4.20", "5.10"]), hi=R.choice(["7.90", "9.80", "12.40"]))
        head = R.choice(P["head"]).format(**v); name = R.choice(P["name"]); sub = R.choice(P["sub"])
        bad = [b.format(**v) for b in R.sample(P["bad"], R.choice([2, 3, 4]))]
        hs = round(min(W, H) * R.uniform(0.09, 0.14))
        align = R.choice(["left", "center"]) if seed >= 3 else "left"
        grad = seed >= 3 and R.random() < 0.4
        bg2 = mix(fg, bg, 0.06) if grad else bg  # 가장 큰 글자
        case = R.choice(["정상", "정상", "작은 글자", "흐린 글자", "작은 글자 일부"])
        accent = R.choice(["#e2482d", "#1f6feb", "#d4a017", fg])
        els = [("기타", name, round(hs * R.uniform(0.32, 0.45)), fg, 700), ("혜택", head, hs, accent if ratio(accent, bg) >= 3 else fg, 800), ("혜택", sub, round(hs * R.uniform(0.40, 0.55)), fg, 500)]
        badsize = []
        for i, b in enumerate(bad):
            if case == "작은 글자" or (case == "작은 글자 일부" and i == 0):
                s = max(9, round(hs * R.uniform(0.14, 0.27))); col = fg
            elif case == "흐린 글자":
                s = round(hs * R.uniform(0.42, 0.55)); col = mix(fg, bg, R.uniform(0.18, 0.32))
            else:
                s = round(hs * R.uniform(0.42, 0.55)); col = fg
            els.append(("불이익", b, s, col, 400)); badsize.append(s)
        ls = max(9, round(hs * R.uniform(0.25, 0.32)))
        for t in LEGAL:
            els.append(("기타", t, ls, mix(fg, bg, 0.75), 400))
        for _try in range(8):
            rows = "".join(f'<div style="font-size:{s}px;color:{c};font-weight:{w};line-height:1.25;margin:{round(s*0.25)}px 0;text-align:{align}">{t}</div>' for _, t, s, c, w in els)
            html = f'<html><body style="margin:0"><div id="b" style="width:{W}px;height:{H}px;background:linear-gradient(160deg,{bg},{bg2});font-family:{font};padding:{round(min(W,H)*0.06)}px;box-sizing:border-box;overflow:hidden">{rows}</div></body></html>'
            pg = br.new_page(viewport={"width": W, "height": H}); pg.set_content(html); pg.wait_for_timeout(120)
            over = pg.evaluate("()=>{const b=document.getElementById('b');return b.scrollHeight>b.clientHeight||b.scrollWidth>b.clientWidth}")
            if not over:
                break
            pg.close()
            els = [(r_, t, max(8, round(s * 0.88)), c, w) for r_, t, s, c, w in els]
        rows = "".join(f'<div style="font-size:{s}px;color:{c};font-weight:{w};line-height:1.25;margin:{round(s*0.25)}px 0;text-align:{align}">{t}</div>' for _, t, s, c, w in els)
        html = f'<html><body style="margin:0"><div id="b" style="width:{W}px;height:{H}px;background:linear-gradient(160deg,{bg},{bg2});font-family:{font};padding:{round(min(W,H)*0.06)}px;box-sizing:border-box;overflow:hidden">{rows}</div></body></html>'
        fn = f"b{seed}_{k:03d}.png"; pg.screenshot(path=str(out / fn), clip={"x": 0, "y": 0, "width": W, "height": H}); pg.close()
        maxs = max(s for _, _, s, _, _ in els)
        small = [t for r_, t, s, c, w in els if r_ == "불이익" and s < maxs / 3]
        faint = [t for r_, t, s, c, w in els if r_ == "불이익" and min(ratio(c, bg), ratio(c, bg2)) < 3]
        items.append({"파일": fn, "종류": kind, "크기": [W, H], "넘침": over, "요소": [{"역할": r_, "글": t, "글자": s, "대비": round(ratio(c, bg), 2)} for r_, t, s, c, w in els],
                      "정답": {"작은 글자": small, "흐린 글자": faint, "위반": bool(small or faint)}})
    br.close()
json.dump(items, open(out / f"truth_{seed}.json", "w"), ensure_ascii=False, indent=1)
print(sum(i["정답"]["위반"] for i in items), "/", len(items), "넘침", sum(i["넘침"] for i in items))
