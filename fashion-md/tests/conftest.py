# 시험이 src 아래 모듈을 바로 불러오게 한다
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
