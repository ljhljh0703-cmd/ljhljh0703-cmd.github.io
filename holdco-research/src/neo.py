# Neo4j 질의 (작업 공간에서는 HTTPS 질의 경로로 접속)
import json, base64, urllib.request
_c = dict(l.strip().split('=', 1) for l in open('/root/.neo4j_conf') if '=' in l)
_pw = open('/root/.neo4j_pw').read().strip()
_auth = 'Basic ' + base64.b64encode(f"{_c['NEO4J_USER']}:{_pw}".encode()).decode()
def q(stmt, **params):
    body = json.dumps({'statement': stmt, 'parameters': params}).encode()
    req = urllib.request.Request(_c['NEO4J_HTTP'], data=body, headers={'Content-Type': 'application/json', 'Authorization': _auth})
    import time
    for i in range(5):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=120)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:500]
            if e.code < 500 and 'reset' not in msg: raise RuntimeError(msg)
            if i == 4: raise RuntimeError(msg)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == 4: raise
        time.sleep(3 * (i + 1))
    f = d['data']['fields']
    return [dict(zip(f, v)) for v in d['data']['values']]
