# 템플릿에 데이터를 넣어 한 장짜리 시연 화면을 만든다
import pathlib
P = pathlib.Path(__file__).parent
html = (P / "page_template.html").read_text().replace("__DATA__", (P / "data.json").read_text())
(P / "index.html").write_text(html)
print(len(html))
