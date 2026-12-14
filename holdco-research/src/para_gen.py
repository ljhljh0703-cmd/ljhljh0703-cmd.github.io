# 바꿔 말한 질문 시험지: 리포트 문항 40개를 엑사원으로 메신저 말투로 바꿔 씀 (앞 20 = 고치기용, 뒤 20 = 손대지 않는 시험용)
import json, random, sys
from llm import ex_chat, jparse
Q = [x for x in json.load(open('../data/questions.json')) if not x['type'].startswith('공시')]
random.seed(29); S = random.sample(Q, 40)
SYS = '너는 증권사 리서치센터 애널리스트다. 사내 메신저로 리서치 검색 도구에 급하게 묻는 말투로 질문을 고쳐 쓴다.'
P = ('아래 질문 40개를 각각 두 가지로 바꿔 써라. 규칙: 뜻(회사, 날짜, 묻는 항목, 최신인지 여부)은 그대로 둔다. '
     '회사 이름은 업계에서 흔히 부르는 줄임말이나 영문, 한글 표기를 섞어도 된다. 날짜는 5월 19일, 26.5.19, 5/19 같은 다른 꼴로 써도 된다. '
     '목표주가는 TP나 목표가, 할인율은 디스카운트나 할인 같은 말로 바꿔도 된다. 존댓말과 반말, 짧은 말을 섞는다. "SK증권 리포트"라는 말은 넣어도 빼도 된다.\n'
     '출력은 JSON 배열 하나: [{"i":번호,"v":["바꾼 질문1","바꾼 질문2"]}, ...]\n\n' +
     '\n'.join(f'{i}. {x["q"]}' for i, x in enumerate(S)))
out = jparse(ex_chat(P, SYS, max_tokens=12000))
rows = []
for o in out:
    x = S[int(o['i'])]
    for v in o['v'][:2]:
        rows.append({'src': x['q'], 'q': v, 'type': x['type'], 'expect': x['expect'], 'split': 'dev' if int(o['i']) < 20 else 'test'})
json.dump(rows, open('../data/para/para_q.json', 'w'), ensure_ascii=False, indent=1)
print(len(rows))
