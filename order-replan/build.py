# 계산기와 입력 표를 한 파일 화면으로 합친다
import json
s=open('page.src.html').read().replace('/*ENGINE*/',open('engine.js').read()).replace('/*DATA*/',json.dumps(json.load(open('data.json')),ensure_ascii=False,separators=(',',':')))
open('index.html','w').write(s)
