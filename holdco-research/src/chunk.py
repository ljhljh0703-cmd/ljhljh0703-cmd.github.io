# 리포트 PDF를 쪽 단위 텍스트로 풀고 조각으로 나눔 (원문은 작업 공간에만, 공개 화면에는 쪽 번호 인용만)
import json, subprocess, re
R = json.load(open('../data/reports.json'))
chunks = []
for r in R:
    pdf = '../data/reports/' + r['file']
    try:
        txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        continue
    for pi, page in enumerate(txt.split('\f'), 1):
        lines = [l.rstrip() for l in page.splitlines() if l.strip()]
        buf, n = [], 0
        for l in lines + ['']:
            if l and n + len(l) < 900:
                buf.append(l); n += len(l); continue
            if buf:
                chunks.append({'id': f"{r['id']}-p{pi}-{len(chunks)}", 'report': r['id'], 'date': r['date'], 'title': r['title'], 'item': r['item'] or '지주회사', 'kind': r['kind'], 'page': pi, 'text': '\n'.join(buf)})
            buf, n = ([l], len(l)) if l else ([], 0)
json.dump(chunks, open('../data/chunks.json', 'w'), ensure_ascii=False)
print(len(R), 'reports', len(chunks), 'chunks', sum(len(c['text']) for c in chunks), 'chars')
