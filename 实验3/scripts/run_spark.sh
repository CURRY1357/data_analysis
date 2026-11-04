#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${SPARK_MASTER:=yarn}"
: "${HADOOP_HOME:=$(dirname "$(dirname "$(readlink -f "$(command -v hadoop)")")")}" 
export HADOOP_CONF_DIR="${HADOOP_CONF_DIR:-$HADOOP_HOME/etc/hadoop}"
BASE="/user/$(id -un)/pagerank_lab"
IN="${BASE}/input/graph.tsv"
OUT="${BASE}/spark_result"
if ! hdfs dfs -test -e "$IN"; then
    hdfs dfs -mkdir -p "${BASE}/input"
    hdfs dfs -put -f "$ROOT/data/graph.tsv" "$IN"
fi
hdfs dfs -rm -r -f "$OUT" >/dev/null 2>&1 || true
spark-submit --master "$SPARK_MASTER" --deploy-mode client \
    "$ROOT/spark/pagerank_spark.py" --input "$IN" --output "$OUT" --iterations 10
mkdir -p "$ROOT/results"
hdfs dfs -cat "$OUT/part-*" > "$ROOT/results/spark_result.txt"
echo "Spark result saved to: $ROOT/results/spark_result.txt"
if [[ -f "$ROOT/results/mr_result.txt" ]]; then
    python3 "$ROOT/scripts/check_results.py" "$ROOT/results/mr_result.txt" "$ROOT/results/spark_result.txt"
fi
