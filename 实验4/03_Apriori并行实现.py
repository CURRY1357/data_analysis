"""设问三：使用已有 Spark 3.5.9 实现并行 Apriori。"""

from __future__ import annotations

import argparse
import math
import time
from operator import add
from pathlib import Path

from pyspark import SparkContext

from common import (
    DATA_FILE,
    MIN_SUPPORT,
    RESULT_DIR,
    _initial_candidates,
    _make_candidates,
    load_transactions,
    save_json,
)


def count_candidates_spark(transaction_rdd, candidates: list[tuple[str, ...]]) -> dict:
    """广播候选项集，在各个分区中统计支持度后汇总。"""
    context = transaction_rdd.context
    candidates_broadcast = context.broadcast(candidates)

    counts = (
        transaction_rdd.flatMap(
            lambda transaction: (
                (candidate, 1)
                for candidate in candidates_broadcast.value
                if all(item in transaction for item in candidate)
            )
        )
        .reduceByKey(add)
        .collectAsMap()
    )
    candidates_broadcast.unpersist()
    return dict(counts)


def apriori_spark(context: SparkContext, transactions: list[set[str]], min_support: float, workers: int):
    """在 Spark RDD 上执行 Apriori，返回结果和分层统计。"""
    transaction_rdd = context.parallelize(transactions, workers).cache()
    transaction_rdd.count()
    minimum_count = math.ceil(len(transactions) * min_support - 1e-12)
    candidates = _initial_candidates(transactions)
    frequent_itemsets: list[dict] = []
    level_summary: list[dict] = []

    while candidates:
        counts = count_candidates_spark(transaction_rdd, candidates)
        frequent = [
            candidate
            for candidate in candidates
            if counts.get(candidate, 0) >= minimum_count
        ]
        level_summary.append(
            {
                "itemset_size": len(candidates[0]),
                "candidate_count": len(candidates),
                "frequent_count": len(frequent),
            }
        )
        for candidate in frequent:
            count = counts[candidate]
            frequent_itemsets.append(
                {
                    "items": list(candidate),
                    "support_count": count,
                    "support": round(count / len(transactions), 6),
                }
            )
        candidates = _make_candidates(frequent)

    transaction_rdd.unpersist()
    frequent_itemsets.sort(key=lambda row: (len(row["items"]), row["items"]))
    return frequent_itemsets, level_summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Spark 并行 Apriori")
    parser.add_argument("--input", type=Path, default=DATA_FILE)
    parser.add_argument("--output", type=Path, default=RESULT_DIR / "parallel_results.json")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    workers = max(1, args.workers)

    transactions = load_transactions(args.input)
    context = SparkContext.getOrCreate()
    context.setLogLevel("WARN")
    start = time.perf_counter()
    frequent, levels = apriori_spark(context, transactions, MIN_SUPPORT, workers)
    elapsed = time.perf_counter() - start
    result = {
        "algorithm": "Apriori",
        "mode": "spark_parallel",
        "framework": "Apache Spark 3.5.9",
        "master": context.master,
        "workers": workers,
        "transaction_count": len(transactions),
        "min_support": MIN_SUPPORT,
        "frequent_itemsets": frequent,
        "levels": levels,
        "elapsed_seconds": round(elapsed, 6),
    }
    save_json(result, args.output)
    print(f"Spark 并行挖掘完成，master：{context.master}，分区数：{workers}")
    print(f"频繁项集数量：{len(frequent)}")
    print(f"运行时间：{elapsed:.6f} 秒")
    print(f"结果文件：{args.output}")
    context.stop()


if __name__ == "__main__":
    main()
