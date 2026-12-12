# OpenDART 호출 공통 함수 (키는 /root/.opendart_key, 응답은 data/raw에 캐시)
import json, os, time, urllib.request, urllib.parse, hashlib
KEY = open('/root/.opendart_key').read().strip()
RAW = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
def get(api, **params):
    q = urllib.parse.urlencode(params)
    fn = os.path.join(RAW, api + '_' + hashlib.md5(q.encode()).hexdigest()[:10] + '.json')
    if os.path.exists(fn):
        return json.load(open(fn))
    url = f'https://opendart.fss.or.kr/api/{api}.json?crtfc_key={KEY}&{q}'
    for i in range(3):
        try:
            d = json.load(urllib.request.urlopen(url, timeout=30)); break
        except Exception as e:
            time.sleep(2); d = {'status': 'ERR', 'message': str(e)}
    d['_params'] = params
    if d.get('status') in ('000', '013'):
        json.dump(d, open(fn, 'w'), ensure_ascii=False)
    time.sleep(0.15)
    return d
