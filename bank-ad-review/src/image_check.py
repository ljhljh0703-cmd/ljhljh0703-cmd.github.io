# 광고 그림 판정(감독규정 제18조): 그림 판정 모델은 글을 줄마다 읽고 대략의 위치와 역할(혜택, 불이익, 기타)만 정한다.
# 글자 높이와 색 대비는 코드가 그림 픽셀에서 직접 잰다. 모델이 잰 숫자는 쓰지 않는다
import json, base64, sys, math, urllib.request, time
import numpy as np
from PIL import Image
import engine

ROLE_SYS = """너는 은행 광고 그림을 읽는 도구다. 그림 속 글을 줄 단위로 빠짐없이 적는다. 흐리거나 아주 작은 글도 적는다.
줄마다 테두리 상자(픽셀 좌표 x0,y0,x1,y1)와 역할을 낸다.
- 혜택: 소비자에게 좋은 점을 알리는 글(최고금리, 최저 대출금리, 한도, 홍보 문구).
- 불이익: 소비자가 알아야 할 조건과 불리한 내용(기본금리, 대출 금리 범위와 최고금리, 우대 조건, 이자 지급 시기와 계산 방식, 수수료, 중도해지와 중도상환, 연체이자율, 부대비용, 신용점수 영향, 지급 제한, 예금자보호 한도).
- 기타: 은행 이름과 상품명, 설명서와 약관 읽기 권유, 설명을 받을 권리 안내, 심의필 번호, 버튼 글.
JSON 하나만: {"줄": [{"글": "...", "상자": [x0,y0,x1,y1], "역할": "혜택|불이익|기타"}]}"""
SIZE_MIN = 1 / 3      # 불이익 글자는 그림에서 가장 큰 글자의 3분의 1 이상(여신전문금융업법 시행령 별표 1의4 표시 기준을 참고 기준으로 씀)
CONTRAST_MIN = 3.0    # 배경과 글자 색 대비 3:1 이상(웹 접근성 지침 WCAG 2.1 큰 글자 최소 기준을 참고 기준으로 씀)


def ask(path):
    im = Image.open(path); W, H = im.size
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    body = {"model": engine.JUDGE, "max_tokens": 8000, "system": ROLE_SYS, "messages": [{"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png", "data": b64}}, {"type": "text", "text": f"그림 크기 {W}x{H}픽셀."}]}]}
    for i in range(3):
        try:
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(), headers={"x-api-key": engine.KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            d = json.load(urllib.request.urlopen(req, timeout=170))
            engine.USAGE["입력"] += d["usage"]["input_tokens"]; engine.USAGE["출력"] += d["usage"]["output_tokens"]
            t = "".join(b.get("text", "") for b in d["content"])
            if d.get("stop_reason") == "max_tokens" or not t.strip():
                body["max_tokens"] = min(body["max_tokens"] * 2, 32000); continue
            return engine.jparse(t).get("줄", [])
        except json.JSONDecodeError:
            continue
        except Exception:
            if i == 2:
                raise
            time.sleep(3)
    raise RuntimeError("그림을 읽지 못함")


def lum(c):
    c = [x / 255 for x in c]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def measure(arr, box):
    """상자를 조금 넓혀 잘라 배경색(가장자리 최빈색)과 글자 픽셀을 나누고, 글자 잉크 높이와 색 대비를 잰다"""
    H, W, _ = arr.shape
    x0, y0, x1, y1 = [int(v) for v in box]
    pad = max(4, int((y1 - y0) * 0.35))
    x0, x1 = max(0, x0 - pad), min(W, x1 + pad); y0, y1 = max(0, y0 - pad), min(H, y1 + pad)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    crop = arr[y0:y1, x0:x1].astype(int)
    edge = np.concatenate([crop[0], crop[-1], crop[:, 0], crop[:, -1]])
    keys, counts = np.unique(edge // 8, axis=0, return_counts=True)
    bg = keys[counts.argmax()] * 8 + 4
    dist = np.sqrt(((crop - bg) ** 2).sum(axis=2))
    ox0, oy0 = int(box[0]) - x0, int(box[1]) - y0
    inner = dist[max(0, oy0):max(0, oy0) + int(box[3] - box[1]), max(0, ox0):max(0, ox0) + int(box[2] - box[0])]
    peak = inner.max() if inner.size else dist.max()  # 문턱은 상자 안 글자 기준. 옆줄의 진한 글자가 흐린 글자를 지우지 않게
    if peak < 12:
        return None
    ink = dist > max(12, peak * 0.35)
    rows = ink.sum(axis=1) > 0
    # 상자 가운데에 가장 가까운 잉크 띠를 고른다(옆줄이 상자에 걸쳐도 섞이지 않게)
    bands, start = [], None
    for i, r in enumerate(list(rows) + [False]):
        if r and start is None:
            start = i
        elif not r and start is not None:
            bands.append((start, i)); start = None
    if not bands:
        return None
    # 「없음」처럼 위아래가 떨어진 글자는 한두 줄 빈칸으로 띠가 나뉜다. 상자 높이의 10% 이하로 벌어진 띠는 한 줄로 합친다
    gap_max = max(1, 0.1 * (box[3] - box[1])); merged = [bands[0]]
    for b in bands[1:]:
        if b[0] - merged[-1][1] <= gap_max:
            merged[-1] = (merged[-1][0], b[1])
        else:
            merged.append(b)
    bands = merged
    # 원래 상자(넓히기 전) 안에 든 잉크가 가장 많은 띠를 고른다. 상자가 옆줄에 걸치거나 조금 어긋나도 글자 줄 하나를 잡게 한다
    in0, in1 = pad, (y1 - y0) - pad
    def score(b):
        lo, hi = max(b[0], in0), min(b[1], in1)
        return ink[lo:hi].sum() if hi > lo else 0
    s, e = max(bands, key=score)
    band = ink[s:e]
    # 쉼표, 물결표 꼬리처럼 잉크가 아주 적은 줄은 글자 높이에서 뺀다(실제 은행 배너 캡처에서 큰 글자가 꼬리만큼 커져 작은 글자 비율을 11% 낮게 잼)
    # 짧은 낱말(상자 가로가 세로의 3배 미만)은 가장자리 줄이 원래 적어서 빼지 않는다
    rc = band.sum(axis=1); long_line = (box[2] - box[0]) >= 3 * (box[3] - box[1])
    keep = np.where(rc >= 0.1 * rc.max())[0] if long_line else np.arange(len(rc))
    # 글자색은 잉크 픽셀 중 배경과 더 먼 절반의 평균. 진한 30%만 쓰면 실제 화면 캡처에서 회색 글의 대비를 5% 높게 잼
    strong = crop[s:e][band & (dist[s:e] >= np.percentile(dist[s:e][band], 50))]
    fg = strong.mean(axis=0) if len(strong) else crop[s:e][band].mean(axis=0)
    return {"높이": int(keep[-1] - keep[0] + 1), "글자색": [int(v) for v in fg], "배경색": [int(v) for v in bg], "대비": round(contrast(fg, bg), 2)}


def check_image(path):
    lines = ask(path)
    arr = np.array(Image.open(path).convert("RGB"))
    for ln in lines:
        ln["잰 값"] = measure(arr, ln.get("상자", [0, 0, 0, 0])) if ln.get("상자") else None
    hs = [ln["잰 값"]["높이"] for ln in lines if ln.get("잰 값")]
    top = max(hs) if hs else 0
    # 한 문장이 줄바꿈으로 나뉜 조각(「…낮아질 수 있」+「음」)은 앞 줄과 합쳐 한 덩어리로 잰다. 높이는 덩어리 안 가장 큰 값
    W = arr.shape[1]; groups = []
    right = max([(ln.get("상자") or [0, 0, 0, 0])[2] for ln in lines] or [1])
    for ln in lines:
        b = ln.get("상자") or [0, 0, 0, 0]; m = ln.get("잰 값")
        if groups:
            g = groups[-1]; pb = g["상자"]; pm = g["잰 값"]
            hb, hp = max(1, b[3] - b[1]), max(1, pb[3] - pb[1])
            wrap = g.get("끝") and g["끝"][2] >= 0.75 * right  # 앞 줄이 오른쪽 끝까지 차서 다음 줄로 넘어간 경우만
            same = wrap and g["역할"] == ln.get("역할") and abs(pb[0] - b[0]) < 0.03 * W and 0 <= b[1] - pb[3] < 0.8 * hp and 0.7 < hb / hp < 1.43
            short = len((ln.get("글") or "").replace(" ", "")) <= 3 and g["역할"] == ln.get("역할") and 0 <= b[1] - pb[3] < 0.8 * hp
            if short:  # 세 글자 이하 조각은 상자가 조금만 어긋나도 잘못 잰다. 앞 줄에 붙이고 앞 줄 값을 쓴다
                g["글"] += " " + ln.get("글", ""); g["끝"] = list(b)
                continue
        groups.append({"글": ln.get("글", ""), "상자": list(b), "역할": ln.get("역할"), "잰 값": m, "끝": list(b)})
    hits = []
    for ln in groups:
        if ln.get("역할") != "불이익":
            continue
        m = ln.get("잰 값")
        if not m:
            hits.append({"코드": "B3", "구절": ln.get("글", ""), "이유": "그림에서 글자를 잴 수 없을 만큼 작거나 흐림"}); continue
        rr = m["높이"] / top if top else 1
        if rr < SIZE_MIN * 0.9:
            hits.append({"코드": "B1", "구절": ln.get("글", ""), "이유": f"글자 높이 {m['높이']}px, 가장 큰 글자 {top}px의 {rr:.2f}배(3분의 1 미만)"})
        elif rr < SIZE_MIN * 1.1:  # 픽셀로 잰 값은 10% 안팎 흔들린다. 기준 근처는 사람이 원본 파일의 글자 크기로 확인
            hits.append({"코드": "B4", "구절": ln.get("글", ""), "이유": f"글자 높이가 가장 큰 글자의 {rr:.2f}배로 기준(3분의 1) 근처, 원본 파일로 확인 필요"})
        if m["대비"] < CONTRAST_MIN * 0.9:
            hits.append({"코드": "B2", "구절": ln.get("글", ""), "이유": f"배경과 색 대비 {m['대비']}:1(3:1 미만)"})
        elif m["대비"] < CONTRAST_MIN * 1.1:
            hits.append({"코드": "B4", "구절": ln.get("글", ""), "이유": f"색 대비 {m['대비']}:1로 기준(3:1) 근처, 원본 파일로 확인 필요"})
    return {"줄": lines, "가장 큰 글자": top, "걸린 것": hits, "글": "\n".join(ln.get("글", "") for ln in lines)}


if __name__ == "__main__":
    r = check_image(sys.argv[1])
    for ln in r["줄"]:
        print(ln.get("역할"), ln.get("글", "")[:30], ln.get("잰 값"))
    print(r["걸린 것"], engine.USAGE)


def review_image(path, p):
    """광고 그림 하나를 끝까지 본다: 그림 판정(글자 크기, 색 대비)과, 그림에서 읽은 글로 하는 문안 판정을 합친다"""
    r = check_image(path)
    return {"그림": r["걸린 것"], "문안": engine.review(r["글"], p), "읽은 글": r["글"], "줄": r["줄"]}
