# 규칙 파일과 보기 자료를 한 화면으로 묶는다
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
s=open('page.src.html').read().replace('/*ENGINE*/',open('engine.js').read()).replace('/*DATA*/',open('data.json').read()); open('index.html','w').write(s)
