#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if ! command -v hadoop >/dev/null || ! command -v hdfs >/dev/null; then
    echo 'ERROR: hadoop/hdfs not on PATH' >&2; exit 1
fi
if [[ -z "${HADOOP_HOME:-}" ]]; then
    HADOOP_HOME="$(dirname "$(dirname "$(readlink -f "$(command -v hadoop)")")")"
fi
STREAM_JAR="$(find "$HADOOP_HOME/share/hadoop/tools/lib" -maxdepth 1 -name 'hadoop-streaming*.jar' -print -quit)"
if [[ -z "$STREAM_JAR" ]]; then
    echo "ERROR: Hadoop Streaming jar missing under $HADOOP_HOME/share/hadoop/tools/lib" >&2; exit 1
fi
python3 "$ROOT/scripts/prepare_graph.py" --graph "$ROOT/data/graph.tsv" --initial "$ROOT/data/initial.tsv" --count "$ROOT/data/node_count.txt"
N="$(cat "$ROOT/data/node_count.txt")"
BASE="/user/$(id -un)/pagerank_lab"
hdfs dfs -mkdir -p "$BASE/input"
hdfs dfs -put -f "$ROOT/data/initial.tsv" "$BASE/input/initial.tsv"
hdfs dfs -put -f "$ROOT/data/graph.tsv" "$BASE/input/graph.tsv"
INPUT="$BASE/input/initial.tsv"
for I in $(seq 1 10); do
    OUT="$(printf '%s/mr_iter_%02d' "$BASE" "$I")"
    hdfs dfs -rm -r -f "$OUT" >/dev/null 2>&1 || true
    echo "========== Hadoop MapReduce iteration ${I}/10 =========="
    hadoop jar "$STREAM_JAR" \
        -D mapreduce.job.reduces=1 \
        -D mapreduce.job.name="pagerank_iteration_${I}" \
        -files "$ROOT/mapreduce/mapper.py,$ROOT/mapreduce/reducer.py" \
        -cmdenv NODE_COUNT="$N" \
        -mapper 'python3 mapper.py' \
        -reducer 'python3 reducer.py' \
        -input "$INPUT" -output "$OUT"
    INPUT="$OUT"
done
mkdir -p "$ROOT/results"
hdfs dfs -cat "$INPUT/part-*" > "$ROOT/results/mr_final.tsv"
python3 "$ROOT/scripts/format_mr.py" "$ROOT/results/mr_final.tsv" "$ROOT/results/mr_result.txt"
echo "HDFS latest output: $INPUT"
echo "Local formatted result: $ROOT/results/mr_result.txt"
