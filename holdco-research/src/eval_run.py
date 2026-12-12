# C4, C5: 아카이브 탐색과 두 기준선을 같은 시험지로 채점 (모델 없음이라 같은 입력이면 같은 결과, 3회 반복으로 확인)
import json, re, sys
from collections import defaultdict
from explorer import archive_answer, baseline
Q = json.load(open('../data/questions.json'))
nv = lambda v: re.sub(r'[,\s%원+]', '', str(v)).replace('조', '')
def score(qq, out):
    t, ex = qq['type'], qq['expect']
    st, v = out['status'], out['value']
    if t == '보류': return st == '보류'
    if t == '충돌':
        vals = v if isinstance(v, list) else [v]
        return st == '충돌' and {nv(x) for x in ex} <= {nv(x) for x in vals}
    if t == '공시 지분(2단계)': return st == '답' and '경유' in str(v)
    if st != '답': return False
    if t.startswith('공시 실적'):
        return nv(v) == nv(ex[0]) or nv(ex[0]) in nv(v)
    return nv(v) in {nv(x) for x in ex}
runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
all_runs = []
for k in range(runs):
    rows = []
    for qq in Q:
        a = archive_answer(qq['q']); b1 = baseline(qq['q'], 'top'); b2 = baseline(qq['q'], 'latest')
        rows.append({'q': qq['q'], 'type': qq['type'], 'expect': qq['expect'], 'archive': {k2: a[k2] for k2 in ('status', 'value', 'answer')}, 'ok_archive': score(qq, a),
                     'base_top': {k2: b1[k2] for k2 in ('status', 'value', 'answer')}, 'ok_top': score(qq, b1), 'base_latest': {k2: b2[k2] for k2 in ('status', 'value', 'answer')}, 'ok_latest': score(qq, b2)})
    all_runs.append(rows)
summ = defaultdict(lambda: [0, 0, 0, 0])
for r in all_runs[0]:
    s = summ[r['type']]; s[0] += 1; s[1] += r['ok_archive']; s[2] += r['ok_top']; s[3] += r['ok_latest']
same = all(json.dumps([x['archive'] for x in all_runs[0]], ensure_ascii=False) == json.dumps([x['archive'] for x in rr], ensure_ascii=False) for rr in all_runs)
out = {'runs': runs, 'identical_runs': same, 'by_type': {k: {'문항': v[0], '아카이브 탐색': v[1], '일반 검색 1순위': v[2], '최신 문서 우선 검색': v[3]} for k, v in summ.items()},
       'total': {'문항': sum(v[0] for v in summ.values()), '아카이브 탐색': sum(v[1] for v in summ.values()), '일반 검색 1순위': sum(v[2] for v in summ.values()), '최신 문서 우선 검색': sum(v[3] for v in summ.values())},
       'rows': all_runs[0]}
json.dump(out, open('../data/eval_run.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, ensure_ascii=False, indent=1))
