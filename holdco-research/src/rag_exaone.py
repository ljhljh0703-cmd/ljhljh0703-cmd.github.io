# 비교 상대 3: 같은 검색 결과 8조각을 K-엑사원에 주고 답을 쓰게 하는 일반 검색+모델 답변 방식. 리포트 문항 187개, 이어 돌리기 가능
import json, re, sys, time, pathlib, requests
from explorer import search
KEY = pathlib.Path('/root/.exaone_key').read_text().strip()
OUT = pathlib.Path('../data/rag_exaone.jsonl')
Q = [x for x in json.load(open('../data/questions.json')) if not x['type'].startswith('공시')]
SYS = ('증권사 리서치 리포트 조각만 근거로 질문에 답한다. 조각마다 리포트 날짜가 있다. '
       '질문에 날짜가 있으면 그 날짜 리포트의 값을, 날짜가 없으면 가장 최신 리포트의 값을 쓴다. '
       '같은 날짜 리포트에서 값이 둘 이상이면 status를 충돌로 하고 value에 값들을 배열로 넣는다. '
       '조각에 근거가 없거나 앞으로의 값처럼 리포트에 없는 것을 물으면 status를 보류로 한다. '
       'JSON 한 개만 출력한다: {"status": "답|충돌|보류", "value": "숫자 또는 의견 글자(단위 없이)", "date": "근거 리포트 날짜", "quote": "근거 문장"}')
def ctx(hits):
    return '\n\n'.join(f"[{i+1}] {h['date']} 「{h['title']}」 {h['page']}쪽\n{h['text'][:2500]}" for i, h in enumerate(hits))
def call(q):
    msgs = [{'role': 'system', 'content': SYS}, {'role': 'user', 'content': f"[조각]\n{ctx(search(q))}\n\n[질문]\n{q}"}]
    for i in range(4):
        r = requests.post('https://api.exaone.ai/v1/chat/completions', headers={'Authorization': f'Bearer {KEY}'}, timeout=240,
                          json={'model': 'k-exaone', 'messages': msgs, 'max_tokens': 6000, 'temperature': 0, 'reasoning_effort': 'low'})
        if r.status_code == 200: return r.json()['choices'][0]['message']['content']
        if r.status_code == 429 and 'limit' in r.text.lower() and i == 3: raise SystemExit('한도: ' + r.text[:200])
        if r.status_code in (401, 403): raise SystemExit(f'{r.status_code} {r.text[:200]}')
        time.sleep(10 * (i + 1))
    raise SystemExit(f'실패 {r.status_code} {r.text[:200]}')
def parse(t):
    t = re.sub(r'<think>.*?</think>', '', t, flags=re.S)
    m = re.search(r'\{.*\}', t, re.S)
    try: d = json.loads(m.group(0))
    except Exception: return {'status': '보류', 'value': '', 'raw': t[-300:]}
    return d
done = {json.loads(l)['q'] for l in OUT.open()} if OUT.exists() else set()
lim = int(sys.argv[1]) if len(sys.argv) > 1 else 999
import concurrent.futures as cf, threading
todo = [x for x in Q if x['q'] not in done][:lim]
lock = threading.Lock(); n = 0
def job(x):
    raw = call(x['q']); return x, raw
with OUT.open('a') as f, cf.ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as ex:
    for x, raw in ex.map(job, todo):
        d = parse(raw)
        with lock:
            f.write(json.dumps({'q': x['q'], 'out': d, 'raw': raw[-1500:]}, ensure_ascii=False) + '\n'); f.flush(); n += 1
        print(n, x['q'][:40], d.get('status'), d.get('value'), flush=True)
print('끝', n, '총', len(done) + n, '/', len(Q))
