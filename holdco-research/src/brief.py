# 지주회사 공시 브리프: 최근 30일 공시를 종류별로 묶고 정정 공시는 최신본으로 표시
import json, re
from llm import chat
F = json.load(open('../data/filings.json'))
CAT = [('지배구조', r'합병|주식교환|분할|최대주주|대량보유|소유상황|출자|지분'), ('자기주식', r'자기주식'), ('실적', r'분기보고서|반기보고서|사업보고서|잠정|영업\(잠정\)'),
       ('IR', r'기업설명회'), ('자금조달', r'증권신고서|투자설명서|사채|발행'), ('계약', r'공급계약|판매')]
ROUTINE = r'대규모기업집단현황공시|동일인등출자계열회사|특수관계인에대한부동산임대|주주명부폐쇄'
def build(since='20261112', until='20261212'):
    out = {}
    for n, rows in F.items():
        items = []
        for r in rows:
            if not (since <= r['rcept_dt'] <= until): continue
            nm = re.sub(r'\s+', ' ', r['report_nm']).strip()
            if re.search(ROUTINE, nm.replace(' ', '')): continue
            cat = next((c for c, p in CAT if re.search(p, nm.replace(' ', ''))), '기타')
            items.append({'date': r['rcept_dt'], 'title': nm, 'cat': cat, 'corrected': nm.startswith('[') and '정정' in nm.split(']')[0],
                          'rcept': r['rcept_no'], 'url': f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={r['rcept_no']}", 'filer': r.get('flr_nm', '')})
        # 같은 제목(정정 표시 제외)이 여러 번 나오면 가장 늦은 것만 정본
        latest = {}
        for it in sorted(items, key=lambda x: x['date']):
            key = re.sub(r'^\[[^\]]*\]', '', it['title'])
            if key in latest: it['supersedes'] = latest[key]['rcept']
            latest[key] = it
        keep = [it for it in items if it['rcept'] in {v['rcept'] for v in latest.values()}]
        out[n] = sorted(keep, key=lambda x: x['date'], reverse=True)
    return out
SYS = '지주회사 담당 애널리스트용 공시 브리프의 첫 문단을 쓴다. 주어진 목록의 사실만 쓰고 3문장 이내. 숫자는 주어진 건수만 쓴다. 목록에 없는 것을 없다고 단정하지 않는다. 해석이나 전망은 쓰지 않는다. 가운뎃점(·)은 쓰지 않는다.'
if __name__ == '__main__':
    b = build()
    stats = {n: {c: sum(1 for x in v if x['cat'] == c) for c, _ in CAT + [('기타', '')]} for n, v in b.items()}
    total = sum(len(v) for v in b.values())
    lines = [f"{n} ({len(v)}건): " + ', '.join(f"{x['date']} {x['title']}" for x in v) for n, v in b.items() if v]
    for i in range(3):
        head = chat(f"기간 2026-11-12~2026-12-12, 9개 지주회사, 주요 공시 {total}건.\n" + '\n'.join(lines), SYS, model='claude-sonnet-5-5', max_tokens=500)
        bad = [(n, int(k)) for n, k in re.findall(r'(SK스퀘어|SK|삼성물산|한화|LS|CJ|LG|현대지에프홀딩스|롯데지주)\s*(\d+)건', head) if int(k) != len(b[n])]
        bad += [int(k) for k in re.findall(r'(\d+)건', head) if int(k) not in {len(v) for v in b.values()} | {total}]
        if not bad: break
    print('건수 검산', 'OK' if not bad else bad)
    json.dump({'since': '2026-11-12', 'until': '2026-12-12', 'total': total, 'head': head, 'stats': stats, 'items': b}, open('../data/brief.json', 'w'), ensure_ascii=False, indent=1)
    print(total); print(head)
