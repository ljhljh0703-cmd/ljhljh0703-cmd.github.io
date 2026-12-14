#!/bin/bash
# K-엑사원 2.5 남은 문항을 하루 한도 안에서 이어 돌린다. 사용: bash run_kex.sh a|b|para
set -u
cd /home/claude/regrag
export API_BASE=https://api.exaone.ai/v1 API_KEY_FILE=/root/.exaone_key API_EXTRA='{"reasoning_effort":"high"}'
case "$1" in
  a) IN=cache/kex_basic_a.json; OUT=results/S8_k-exaone-2.5_basic.jsonl;;
  b) IN=cache/kex_basic_b.json; OUT=results/S8_k-exaone-2.5_basic.jsonl;;
  para) IN=cache/kex_para.json; OUT=results/S8_k-exaone-2.5_para.jsonl;;
esac
python3 eval/exaone_job.py run $IN $OUT api:k-exaone 1 >> /tmp/kex_$1.log 2>&1
echo "끝: $(wc -l < $OUT)줄" >> /tmp/kex_$1.log
