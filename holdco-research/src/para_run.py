# 바꿔 말한 질문 80개: 아카이브 탐색과 두 기준선 채점 + 탐색 응답 시간 (고치기 전 점수는 para_before에 손으로 남김)
import json, time, statistics
from explorer import archive_answer, baseline
ns = {}; exec(open('eval_run.py').read().split('runs = int')[0], ns); score = ns['score']
P = json.load(open('../data/para/para_q.json'))
rows, ms = [], []
for r in P:
    t0 = time.perf_counter(); a = archive_answer(r['q']); ms.append((time.perf_counter() - t0) * 1000)
    b1 = baseline(r['q'], 'top'); b2 = baseline(r['q'], 'latest')
    pick = lambda x: {k: x[k] for k in ('status', 'value', 'answer')}
    rows.append(dict(r, archive=pick(a), ok_archive=score(r, a), base_top=pick(b1), ok_top=score(r, b1), base_latest=pick(b2), ok_latest=score(r, b2)))
summ = {}
for sp in ('dev', 'test'):
    R = [x for x in rows if x['split'] == sp]
    summ[sp] = {'문항': len(R), '아카이브 탐색': sum(x['ok_archive'] for x in R), '일반 검색 1순위': sum(x['ok_top'] for x in R), '최신 문서 우선 검색': sum(x['ok_latest'] for x in R)}
out = {'before_fix': {'dev': 30, 'test': 31}, 'after': summ, 'archive_ms': {'median': round(statistics.median(ms)), 'p95': round(sorted(ms)[int(len(ms) * .95)])}, 'rows': rows}
json.dump(out, open('../data/para/para_run.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, ensure_ascii=False))
