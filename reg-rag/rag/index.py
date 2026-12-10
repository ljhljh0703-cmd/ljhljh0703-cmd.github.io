# 조각 묶음별로 벡터와 BM25 색인을 만들고 찾는다.
import json, re, pathlib, pickle
import numpy as np
from chunk import fixed_chunks, struct_chunks
ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"; CACHE.mkdir(exist_ok=True)
EMB = "intfloat/multilingual-e5-small"
_model = None; _kiwi = None

def model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(EMB)
    return _model

def toks(t):
    global _kiwi
    if _kiwi is None:
        from kiwipiepy import Kiwi
        _kiwi = Kiwi()
    t = re.sub(r"[─━│┃┌┐└┘├┤┬┴┼┏┓┗┛┠┨┯┷┿╂┰┸┝┥┣┫┳┻╋┕┙┍┑]", " ", t)
    out = []
    for tk in _kiwi.tokenize(t):
        if tk.tag[0] in "NVS" or tk.tag in ("SN", "SL", "XR"):
            out.append(tk.form.lower())
    return out

class Index:
    def __init__(self, name):
        self.name = name
        p = CACHE / f"{name}.pkl"
        if p.exists():
            d = pickle.load(open(p, "rb"))
        else:
            chunks = {"base": lambda: fixed_chunks(), "struct": lambda: struct_chunks(), "dated": lambda: struct_chunks(with_dates=True)}[name]()
            vecs = model().encode(["passage: " + c["text"] for c in chunks], batch_size=64, normalize_embeddings=True, show_progress_bar=True)
            d = {"chunks": chunks, "vecs": vecs.astype(np.float32), "toks": [toks(c["text"]) for c in chunks]}
            pickle.dump(d, open(p, "wb"))
        self.chunks, self.vecs = d["chunks"], d["vecs"]
        from rank_bm25 import BM25Okapi
        self.bm25 = BM25Okapi(d["toks"])

    def search(self, query, k=8, asof=None, hybrid=False, pool=60):
        qv = model().encode(["query: " + query], normalize_embeddings=True)[0]
        mask = np.ones(len(self.chunks), bool)
        if asof:
            mask = np.array([(c["start"] or "0") <= asof < (c["end"] or "99999999") for c in self.chunks])
        vs = self.vecs @ qv
        vs[~mask] = -9
        vrank = np.argsort(-vs)[:pool]
        if not hybrid:
            return [self.chunks[i] for i in vrank[:k]]
        bs = self.bm25.get_scores(toks(query))
        bs[~mask] = -9
        brank = np.argsort(-bs)[:pool]
        score = {}
        for r, i in enumerate(vrank): score[i] = score.get(i, 0) + 1 / (60 + r)
        for r, i in enumerate(brank):
            if bs[i] > 0: score[i] = score.get(i, 0) + 1 / (60 + r)
        top = sorted(score, key=lambda i: -score[i])[:k]
        return [self.chunks[i] for i in top]
