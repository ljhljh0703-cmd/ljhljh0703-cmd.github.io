# 감사 기록: 한 줄마다 앞 줄의 해시를 이어 붙여, 중간 기록을 고치거나 지우면 검사에서 드러나게 한다
import hashlib, json, pathlib, threading, time
LOCK = threading.Lock()  # 여러 건을 동시에 돌려도 앞 해시를 읽고 쓰는 사이에 끼어들지 못하게
LOG = pathlib.Path(__file__).resolve().parent / "data" / "audit.jsonl"
USERS = {"kim.sales": "작성자", "park.sales": "작성자", "lee.compliance": "준법감시인"}


def _last_hash():
    if not LOG.exists():
        return "0" * 64
    lines = LOG.read_text(encoding="utf-8").splitlines()
    return json.loads(lines[-1])["해시"] if lines else "0" * 64


def record(case, who, step, detail):
    with LOCK:
        return _record(case, who, step, detail)


def _record(case, who, step, detail):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"시각": time.strftime("%Y-%m-%dT%H:%M:%S"), "건": case, "누가": who, "역할": USERS.get(who, "도구"), "단계": step, "내용": detail, "앞 해시": _last_hash()}
    row["해시"] = hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def verify():
    """반환: (맞음 여부, 깨진 줄 번호 또는 None, 줄 수)"""
    prev = "0" * 64
    lines = LOG.read_text(encoding="utf-8").splitlines() if LOG.exists() else []
    for i, line in enumerate(lines):
        row = json.loads(line)
        h = row.pop("해시")
        if row["앞 해시"] != prev or hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True).encode()).hexdigest() != h:
            return False, i + 1, len(lines)
        prev = h
    return True, None, len(lines)


def can_approve(who, author):
    if USERS.get(who) != "준법감시인":
        return False, "준법감시인만 승인할 수 있음"
    if who == author:
        return False, "작성자는 자기 문안을 승인할 수 없음"
    return True, ""
