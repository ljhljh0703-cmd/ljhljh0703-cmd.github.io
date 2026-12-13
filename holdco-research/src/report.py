# 보고자료 생성: SK 분기 실적 코멘트(검산 통과분만 출력)
import json
from neo import q
from llm import ex_chat, jparse
from checker import check
def fin_table():
    rows = q("MATCH (:Company {key:'00181712'})-[:REPORTED]->(f:FinFact)-[:FROM]->(fi:Filing) RETURN f.period AS p, f.account AS a, f.value AS v, f.restated AS r, fi.rcept AS rc")
    t, src = {}, {}
    for x in rows:
        t[(x['p'], x['a'] + ('(재작성)' if x['r'] else ''))] = x['v']; src[(x['p'], x['a'] + ('(재작성)' if x['r'] else ''))] = x['rc']
    return t, src
def build(target='2026Q3', yoy='2025Q3', qoq='2026Q2'):
    t, src = fin_table()
    tab = {}
    for a in ['매출', '영업이익', '지배주주순이익', '지분법손익']:
        cur = t[(target, a)]; prev = t.get((yoy, a + '(재작성)'), t.get((yoy, a))); pq = t[(qoq, a)]
        tab[(target, a)] = cur; tab[(yoy, a)] = prev; tab[(qoq, a)] = pq
        tab[('chg', target, yoy, a)] = (cur - prev) / abs(prev) * 100
        tab[('chg', target, qoq, a)] = (cur - pq) / abs(pq) * 100
    return tab, src
SYS = '''지주회사 담당 애널리스트의 분기 실적 코멘트 초안을 쓴다. 표에 있는 숫자만 쓰고, 조 단위는 소수 둘째 자리까지, 증감률은 소수 첫째 자리까지 쓴다.
4~6문장. 첫 문장에 매출과 영업이익을 쓴다. 지배주주순이익과 지분법손익의 전년 동기, 전분기 증감도 쓴다. 표에 없는 원인 풀이, 평가, 꾸밈말(큰 폭, 크게, 기여, 영향, 견인, 호조 등)은 쓰지 않는다. 투자의견이나 목표주가는 쓰지 않는다. 문장 끝마다 근거 번호를 [1]처럼 단다.'''
def write(tab, src, target='2026Q3', yoy='2025Q3', qoq='2026Q2', tries=4):
    lines = []
    refs = {}
    for k, v in tab.items():
        if k[0] == 'chg':
            lines.append(f"{k[3]} {k[1]} vs {k[2]}: {v:+.1f}%")
        else:
            key = (k[0], k[1] + '(재작성)') if (k[0], k[1] + '(재작성)') in src and k[0] == yoy else k
            rc = src.get(key, src.get(k)); refs.setdefault(rc, len(refs) + 1)
            lines.append(f"{k[0]} {k[1]}: {v / 1e12:.2f}조원 [근거 {refs[rc]}]" + (' (2026 보고서 재작성 비교 수치)' if key != k else ''))
    p = f"대상 기간 {target}, 전년 동기 {yoy}, 전분기 {qoq}. 표:\n" + '\n'.join(lines)
    log = []
    for i in range(tries):
        txt = ex_chat(p + (f"\n지난 초안의 검산 오류: {log[-1]['errors']} 를 고쳐 다시 쓴다." if log else ''), SYS)
        errs = check(txt, tab, target, yoy, qoq, extra_allowed={f'{i}' for i in range(1, 10)})
        log.append({'try': i + 1, 'text': txt, 'errors': errs})
        if not errs: break
    return {'text': txt if not errs else '', 'passed': not errs, 'log': log, 'refs': {v: f'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={k}' for k, v in refs.items()}}
if __name__ == '__main__':
    tab, src = build()
    r = write(tab, src); r['model'] = 'K-엑사원'
    json.dump(r, open('../data/sk_comment.json', 'w'), ensure_ascii=False, indent=1)
    print(r['passed'], len(r['log'])); print(r['text'] or r['log'][-1])
