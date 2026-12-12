# 리포트 조각에서 숫자 사실(회사, 항목, 값, 원문 인용)을 뽑고 원문 대조로 검증
import json, re, concurrent.futures as cf
from llm import chat, jparse, USAGE
C = json.load(open('../data/chunks.json'))
kw = re.compile('할인율|목표주가|NAV|투자의견|순차입금|지분율|목표 시가총액')
C = [c for c in C if kw.search(c['text'])]
COS = 'SK, SK스퀘어, 삼성물산, 한화, LS, CJ, LG, 현대지에프홀딩스, 롯데지주, 9개사 합산, 그 밖의 회사는 원문 이름'
METRICS = ['NAV 대비 할인율', '목표 할인율', '목표주가', '투자의견', 'NAV', '순차입금', '시가총액', '지분율', 'PBR']
SYS = '증권사 리서치 리포트 조각에서 숫자 사실만 뽑는다. 추측하지 않는다. JSON 배열만 출력한다.'
def ask(c):
    p = f"""리포트 날짜: {c['date']} / 제목: {c['title']} / 대상: {c['item']}
조각:
<<<
{c['text']}
>>>
아래 항목에 해당하는 사실만 뽑아 JSON 배열로 답한다. 없으면 [].
항목: {', '.join(METRICS)}
각 원소: {{"entity": "회사 이름({COS})", "metric": "항목 중 하나", "target": "지분율이면 피출자 회사 이름, 아니면 빈 문자열", "value": "원문에 적힌 숫자 그대로(단위 제외, 투자의견은 매수 등 글자)", "unit": "%, 원, 십억원, 억원, 배 등", "asof": "원문에 기준 시점이 적혀 있으면 그대로, 없으면 빈 문자열", "quote": "값이 들어 있는 원문 한 줄을 그대로 복사(80자 이내)"}}
표의 열 머리와 행 이름을 보고 어느 회사 값인지 확실할 때만 넣는다. 과거 추이 그래프의 축 눈금은 넣지 않는다."""
    try:
        return c, jparse(chat(p, SYS))
    except Exception as e:
        return c, []
sp = lambda s: re.sub(r'\s+', '', s)
out, bad = [], 0
with cf.ThreadPoolExecutor(6) as ex:
    for c, fs in ex.map(ask, C):
        for f in fs if isinstance(fs, list) else []:
            if not isinstance(f, dict) or not f.get('value'): continue
            ok = sp(str(f.get('quote', ''))) in sp(c['text']) and sp(str(f['value'])) in sp(str(f.get('quote', '')))
            f.update({'chunk': c['id'], 'report': c['report'], 'date': c['date'], 'page': c['page'], 'title': c['title'], 'verified': ok})
            out.append(f); bad += (not ok)
json.dump(out, open('../data/facts.json', 'w'), ensure_ascii=False, indent=0)
print('facts', len(out), 'unverified', bad, USAGE)
