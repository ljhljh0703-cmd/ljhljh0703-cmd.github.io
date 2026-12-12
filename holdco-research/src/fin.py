# SK 연결 분기 실적 표 (공시 원값, 4분기 = 연간 - 1~3분기 합)
import json
F = json.load(open('../data/sk_fin.json'))
ACC = {'ifrs-full_Revenue': '매출', 'dart_OperatingIncomeLoss': '영업이익', 'ifrs-full_ProfitLossAttributableToOwnersOfParent': '지배주주순이익',
       'ifrs-full_ShareOfProfitLossOfContinuingOperationsOfAssociatesAndJointVenturesAccountedForUsingEquityMethod': '지분법손익'}
Q = {'11013': 'Q1', '11012': 'Q2', '11014': 'Q3'}
def table():
    out = {}
    for y in ['2025', '2026']:
        for r, qn in Q.items():
            d = F.get(f'{y}|{r}|CFS')
            if not d: continue
            for x in d['list']:
                if x['account_id'] in ACC and x['sj_div'] in ('IS', 'CIS'):
                    out[(f'{y}{qn}', ACC[x['account_id']])] = {'value': int(x['thstrm_amount']), 'rcept': x['rcept_no']}
                    pv = x.get('frmtrm_q_amount') or x.get('frmtrm_amount')
                    if y == '2026' and pv not in (None, '', '-'):
                        out[(f'2025{qn}', ACC[x['account_id']] + '(재작성)')] = {'value': int(pv), 'rcept': x['rcept_no'], 'derived': '2026 보고서의 전년 동기 비교 수치'}
        d = F.get(f'{y}|11011|CFS')
        if d:
            for x in d['list']:
                if x['account_id'] in ACC and x['sj_div'] in ('IS', 'CIS'):
                    a = ACC[x['account_id']]
                    qs = [out.get((f'{y}Q{i}', a)) for i in (1, 2, 3)]
                    if all(qs):
                        out[(f'{y}Q4', a)] = {'value': int(x['thstrm_amount']) - sum(v['value'] for v in qs), 'rcept': x['rcept_no'], 'derived': '연간 - 1~3분기'}
    return out
if __name__ == '__main__':
    t = table()
    for k in sorted(t): print(k, round(t[k]['value'] / 1e12, 3), '조', t[k]['rcept'], t[k].get('derived', ''))
    json.dump([{'period': k[0], 'account': k[1], **v} for k, v in sorted(t.items())], open('../data/sk_quarterly.json', 'w'), ensure_ascii=False, indent=0)
