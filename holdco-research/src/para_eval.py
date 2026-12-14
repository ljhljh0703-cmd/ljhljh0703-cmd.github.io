# 바꿔 말한 질문 채점: 원래 채점 함수 그대로, 고치기용(dev)과 시험용(test) 따로 집계
import json, sys
sys.argv = sys.argv[:1]
from explorer import archive_answer
import importlib.util
spec = importlib.util.spec_from_file_location('er', 'eval_run.py')
src = open('eval_run.py').read().split('runs = int')[0]
ns = {}; exec(src, ns); score = ns['score']
P = json.load(open('../data/para/para_q.json'))
res = {'dev': [0, 0], 'test': [0, 0]}; fails = []
for i, r in enumerate(P):
    a = archive_answer(r['q']); ok = score(r, a)
    res[r['split']][0] += 1; res[r['split']][1] += ok
    if not ok: fails.append((i, r['split'], r['q'], r['expect'], a['status'], a['value']))
out = sys.argv[0]
print(json.dumps(res, ensure_ascii=False))
for f in fails: print(f)
