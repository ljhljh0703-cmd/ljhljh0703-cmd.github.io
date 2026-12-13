# Claude API 호출 (키는 /root/.anthropic_key), 사용량 기록
import json, urllib.request, time, threading
KEY = open('/root/.anthropic_key').read().strip()
USAGE = {'in': 0, 'out': 0, 'calls': 0}
_lock = threading.Lock()
def chat(prompt, system='', model='claude-haiku-5-5', max_tokens=2000, temperature=0):
    body = {'model': model, 'max_tokens': max_tokens, 'messages': [{'role': 'user', 'content': prompt}]}
    if system: body['system'] = system
    if 'haiku' not in model: body['thinking'] = {'type': 'between_tools'}
    for i in range(5):
        try:
            req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=json.dumps(body).encode(),
                headers={'x-api-key': KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
            d = json.load(urllib.request.urlopen(req, timeout=180))
            with _lock:
                USAGE['in'] += d['usage']['input_tokens']; USAGE['out'] += d['usage']['output_tokens']; USAGE['calls'] += 1
            return next(b['text'] for b in d['content'] if b.get('type') == 'text')
        except urllib.error.HTTPError as e:
            err = e.read().decode()[:300]
            if e.code == 400: raise RuntimeError(err)
            time.sleep(3 * (i + 1))
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    raise RuntimeError(str(err))
def jparse(t):
    t = t.strip().replace('```json', '').replace('```', '')
    starts = [i for i in (t.find('['), t.find('{')) if i >= 0]
    if not starts: raise ValueError('no json: ' + t[:200])
    st = min(starts); op = t[st]; cl = ']' if op == '[' else '}'
    depth, ins, esc = 0, False, False
    for i in range(st, len(t)):
        ch = t[i]
        if ins:
            if esc: esc = False
            elif ch == '\\': esc = True
            elif ch == '"': ins = False
            continue
        if ch == '"': ins = True
        elif ch == op: depth += 1
        elif ch == cl:
            depth -= 1
            if depth == 0: return json.loads(t[st:i + 1])
    raise ValueError('unclosed json: ' + t[-200:])

def ex_chat(prompt, system='', max_tokens=6000):
    """K-엑사원(OpenAI 호환 API) 호출. 추론 과정을 뺀 답만 돌려줌"""
    import pathlib, re as _re, time as _t
    k = pathlib.Path('/root/.exaone_key').read_text().strip()
    msgs = ([{'role': 'system', 'content': system}] if system else []) + [{'role': 'user', 'content': prompt}]
    body = json.dumps({'model': 'k-exaone', 'messages': msgs, 'max_tokens': max_tokens, 'temperature': 0, 'reasoning_effort': 'low'}).encode()
    for i in range(4):
        try:
            req = urllib.request.Request('https://api.exaone.ai/v1/chat/completions', data=body, headers={'Authorization': 'Bearer ' + k, 'content-type': 'application/json'})
            d = json.load(urllib.request.urlopen(req, timeout=240))
            return _re.sub(r'<think>.*?</think>', '', d['choices'][0]['message']['content'], flags=_re.S).strip()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403): raise
            _t.sleep(10 * (i + 1))
    raise RuntimeError('엑사원 호출 실패')
