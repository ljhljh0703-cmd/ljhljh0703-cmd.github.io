# 리포트 조각을 그래프에 적재: 키워드 색인(cjk)과 벡터 색인(다국어 MiniLM 384차원)
import json
from fastembed import TextEmbedding
from neo import q
C = json.load(open('../data/chunks.json'))
R = json.load(open('../data/reports.json'))
m = TextEmbedding('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
vecs = list(m.embed([c['title'] + '\n' + c['text'][:1500] for c in C], batch_size=32))
for c, v in zip(C, vecs): c['emb'] = [round(float(x), 5) for x in v]
json.dump([{'id': c['id'], 'emb': c['emb']} for c in C], open('../data/chunk_emb.json', 'w'))
q('MATCH (n:Chunk) DETACH DELETE n'); q('MATCH (n:Report) DETACH DELETE n')
q("CREATE FULLTEXT INDEX chunk_text IF NOT EXISTS FOR (c:Chunk) ON EACH [c.text] OPTIONS {indexConfig: {`fulltext.analyzer`: 'cjk'}}")
q("CREATE VECTOR INDEX chunk_vec IF NOT EXISTS FOR (c:Chunk) ON c.emb OPTIONS {indexConfig: {`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}}")
q('UNWIND $rows AS r MERGE (d:Report {id: r.id}) SET d.date = r.date, d.title = r.title, d.item = r.item, d.kind = r.kind, d.url = r.url', rows=R)
for i in range(0, len(C), 200):
    q('''UNWIND $rows AS r MATCH (d:Report {id: r.report}) CREATE (c:Chunk {id: r.id, page: r.page, date: r.date, item: r.item, text: r.text, emb: r.emb})
         CREATE (c)-[:PART_OF]->(d)''', rows=[{k: c[k] for k in ('id', 'report', 'page', 'date', 'item', 'text', 'emb')} for c in C[i:i + 200]])
q("MATCH (c:Chunk), (co:Company {holdco:true}) WHERE c.item = co.name MERGE (c)-[:ABOUT]->(co)")
print(q('MATCH (c:Chunk) RETURN count(c) AS n'), q('MATCH (c:Chunk)-[:ABOUT]->() RETURN count(c) AS n'))
