# 금융소비자보호법과 시행령의 광고, 설명의무 조문을 법제처 공동활용 API로 받아 data/law/ 에 원문 그대로 저장한다
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "daeryun-2026" / "legal-demo"))
import lawapi
OUT = pathlib.Path(__file__).parent / "data" / "law"
OUT.mkdir(parents=True, exist_ok=True)
JOBS = {"법": ("277247", ["001900", "002200"]), "시행령": ("285715", ["001300", "001700", "001800", "001900", "002000", "002100"])}
for name, (mst, jos) in JOBS.items():
    for jo in jos:
        d = lawapi._get("lawService.do", {"target": "law", "MST": mst, "JO": jo})
        (OUT / f"{name}_{jo}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, jo, len(json.dumps(d, ensure_ascii=False)))
