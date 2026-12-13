# 엑사원 검색+답변 결과를 같은 채점 규칙으로 매겨 eval_run.json에 열 하나로 붙임(리포트 문항만, 공시 문항은 빈칸)
import json, re, collections
src = open('eval_run.py').read(); exec(src[src.index('nv = lambda'):src.index('runs = int')])  # 같은 채점 함수
ev = json.load(open('../data/eval_run.json'))
R = {json.loads(l)['q']: json.loads(l)['out'] for l in open('../data/rag_exaone.jsonl')}
def man(v):
    s = re.sub(r'\(.*?\)', '', str(v or '')).strip()
    m = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*만\s*원?\s*', s)
    return f"{int(float(m.group(1)) * 10000)}" if m else s
k = '엑사원 검색 답변'; n = 0
for r in ev['rows']:
    o = R.get(r['q'])
    if o is None: continue
    st = {'답': '답', '충돌': '충돌', '보류': '보류'}.get(str(o.get('status')), '보류')
    v = o.get('value'); v = [man(x) for x in v] if isinstance(v, list) else man(v)
    if st == '답' and isinstance(v, list): v = v[0] if v else ''
    ans = f"{o.get('date') or ''} {('값 ' + ', '.join(map(str, v)) if isinstance(v, list) else v) if st != '보류' else '보류'}".strip()
    if o.get('quote'): ans += f" (근거: {str(o['quote'])[:120]})"
    out = {'status': st, 'value': v, 'answer': ans}
    r['base_rag'] = out; r['ok_rag'] = score(r, out); n += 1
for t, v in ev['by_type'].items():
    rows = [r for r in ev['rows'] if r['type'] == t]
    v[k] = sum(r.get('ok_rag', False) for r in rows) if all('base_rag' in r for r in rows) else None
rep = [r for r in ev['rows'] if not r['type'].startswith('공시')]
ev['report_total'] = {'문항': len(rep), '아카이브 탐색': sum(r['ok_archive'] for r in rep), '일반 검색 1순위': sum(r['ok_top'] for r in rep),
                      '최신 문서 우선 검색': sum(r['ok_latest'] for r in rep), k: sum(r.get('ok_rag', False) for r in rep), '채점한 수': n}
json.dump(ev, open('../data/eval_run.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(ev['report_total'], ensure_ascii=False)); print({t: v.get(k) for t, v in ev['by_type'].items()})
