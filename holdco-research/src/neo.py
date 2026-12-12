# Neo4j 질의 (작업 공간에서는 HTTPS 질의 경로로 접속)
import json, base64, urllib.request
_c = dict(l.strip().split('=', 1) for l in open('/root/.neo4j_conf') if '=' in l)
_pw = open('/root/.neo4j_pw').read().strip()
_auth = 'Basic ' + base64.b64encode(f"{_c['NEO4J_USER']}:{_pw}".encode()).decode()
def q(stmt, **params):
    body = json.dumps({'statement': stmt, 'parameters': params}).encode()
    req = urllib.request.Request(_c['NEO4J_HTTP'], data=body, headers={'Content-Type': 'application/json', 'Authorization': _auth})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode()[:500])
    f = d['data']['fields']
    return [dict(zip(f, v)) for v in d['data']['values']]
