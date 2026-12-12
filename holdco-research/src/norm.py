# 회사 이름 정규화 (출자 현황 표기와 공시 고유번호 표기를 맞춤)
import re
ALIAS = {'LS일렉트릭': 'LSELECTRIC', 'LSELECTRIC': 'LSELECTRIC', 'CJENM': 'CJENM', 'CJ이엔엠': 'CJENM', 'CJCGV': 'CJCGV', 'CJ씨지브이': 'CJCGV'}
def norm(s):
    s = s.replace('\n', '')
    s = re.sub(r'\(\*[^)]*\)', '', s)
    s = re.sub(r'\(舊[^)]*\)|\([^)]*우선주[^)]*\)', '', s)
    s = s.replace('㈜', '').replace('(주)', '').replace('주식회사', '')
    s = re.sub(r'\s+', '', s).upper()
    for a, b in [('에스케이', 'SK'), ('엘지', 'LG'), ('씨제이', 'CJ'), ('엘에스', 'LS')]:
        if s.startswith(a.upper()):
            s = b + s[len(a):]
    return ALIAS.get(s, s)
