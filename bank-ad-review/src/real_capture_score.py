# 실제 화면 캡처 측정 결과를 줄 단위로 채점한다. 모든 줄을 불이익 글이라고 가정하고 크기, 대비 판정이 정답(코드 값)과 맞는지 본다
import json, statistics as st
import image_check as ic
import real_capture_eval as rce

rows, screens = rce.evaluate(json.load(open(rce.CACHE)))
cov = [x for x in rows if x["코드상자비율"] and x["코드상자비율"] > 1.2]  # 팝업에 가려진 줄(코드상자로 잰 높이가 가장 큰 글자보다 큼)
rows = [x for x in rows if x not in cov]
read = [x for x in rows if x["읽음"]]
small = [x for x in read if x["정답비율"] < 1]
e = [x["모델비율"] / x["정답비율"] - 1 for x in small]
c = [x["모델대비"] / x["정답대비"] - 1 for x in read]


def decide(ratio, con):
    s = "B1" if ratio < ic.SIZE_MIN * 0.9 else ("B4" if ratio < ic.SIZE_MIN * 1.1 else "통과")
    k = "B2" if con < ic.CONTRAST_MIN * 0.9 else ("B4" if con < ic.CONTRAST_MIN * 1.1 else "통과")
    return s, k


tab = {"크기": {}, "대비": {}}
for x in read:
    s, k = decide(x["모델비율"], x["모델대비"])
    ts = "위반" if x["정답비율"] < ic.SIZE_MIN else "정상"
    tk = "위반" if x["정답대비"] < ic.CONTRAST_MIN else "정상"
    tab["크기"][f"{ts}→{s}"] = tab["크기"].get(f"{ts}→{s}", 0) + 1
    tab["대비"][f"{tk}→{k}"] = tab["대비"].get(f"{tk}→{k}", 0) + 1
out = {"화면": len(screens), "정답 줄": len(rows) + len(cov), "팝업에 가려 뺀 줄": len(cov), "읽은 줄": len(read),
       "크기 비율 오차": {"평균": round(st.mean(e), 3), "절대 평균": round(st.mean(map(abs, e)), 3), "최소": round(min(e), 3), "최대": round(max(e), 3)},
       "대비 오차": {"평균": round(st.mean(c), 3), "최소": round(min(c), 3), "최대": round(max(c), 3)},
       "판정": tab, "코드에 없는 글": sum(len(s["코드에 없는 글"]) for s in screens)}
json.dump(out, open("results/real_capture_score.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
worst = sorted(small, key=lambda x: abs(x["모델비율"] / x["정답비율"] - 1))[-5:]
for x in worst:
    print(x["화면"], x["글"][:20], x["정답비율"], x["모델비율"])
