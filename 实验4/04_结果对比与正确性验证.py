"""设问四：比较串行与 Spark 并行结果，并验证结果完全一致。"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
from pathlib import Path

from common import DATA_FILE, MIN_SUPPORT, RESULT_DIR, load_transactions, run_serial, save_json


ROOT = Path(__file__).resolve().parent
SPARK_JOB = ROOT / "03_Apriori并行实现.py"


def itemset_signature(result: dict) -> list[tuple[tuple[str, ...], int]]:
    return [
        (tuple(row["items"]), row["support_count"])
        for row in result["frequent_itemsets"]
    ]


def find_spark_submit() -> str:
    from_path = os.environ.get("SPARK_SUBMIT")
    if from_path:
        return from_path
    installed = shutil.which("spark-submit")
    if installed:
        return installed
    return "/home/hadoop/software/spark-3.5.9/bin/spark-submit"


def run_spark_job(workers: int) -> dict:
    output_file = RESULT_DIR / "parallel_results.json"
    command = [
        find_spark_submit(),
        "--master",
        f"local[{workers}]",
        str(SPARK_JOB),
        "--input",
        str(DATA_FILE),
        "--output",
        str(output_file),
        "--workers",
        str(workers),
    ]
    environment = os.environ.copy()
    spark_python = environment.get("PYSPARK_PYTHON", "/usr/bin/python3")
    environment["PYSPARK_PYTHON"] = spark_python
    environment["PYSPARK_DRIVER_PYTHON"] = environment.get("PYSPARK_DRIVER_PYTHON", spark_python)
    subprocess.run(command, cwd=ROOT, env=environment, check=True)
    with output_file.open("r", encoding="utf-8") as file:
        return json.load(file)


def main() -> None:
    parser = argparse.ArgumentParser(description="比较串行与 Spark 并行 Apriori")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    workers = max(1, args.workers)

    transactions = load_transactions(DATA_FILE)
    serial_result = run_serial(transactions, MIN_SUPPORT)
    parallel_result = run_spark_job(workers)

    same_itemsets = itemset_signature(serial_result) == itemset_signature(parallel_result)
    same_levels = serial_result["levels"] == parallel_result["levels"]
    same_result = same_itemsets and same_levels
    serial_time = serial_result["elapsed_seconds"]
    parallel_time = parallel_result["elapsed_seconds"]
    speedup = serial_time / parallel_time if parallel_time else 0.0

    comparison = {
        "transaction_count": len(transactions),
        "min_support": MIN_SUPPORT,
        "workers": workers,
        "spark_master": parallel_result.get("master", f"local[{workers}]"),
        "serial_time_seconds": serial_time,
        "parallel_time_seconds": parallel_time,
        "speedup": round(speedup, 4),
        "serial_itemset_count": len(serial_result["frequent_itemsets"]),
        "parallel_itemset_count": len(parallel_result["frequent_itemsets"]),
        "same_itemsets": same_itemsets,
        "same_level_summary": same_levels,
        "same_result": same_result,
        "serial_levels": serial_result["levels"],
        "parallel_levels": parallel_result["levels"],
    }
    save_json(comparison, RESULT_DIR / "comparison.json")
    save_json(serial_result, RESULT_DIR / "serial_results.json")

    with (RESULT_DIR / "comparison.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("指标", "串行", "Spark 并行"))
        writer.writerow(("运行时间（秒）", serial_time, parallel_time))
        writer.writerow(("频繁项集数量", comparison["serial_itemset_count"], comparison["parallel_itemset_count"]))
        writer.writerow(("结果是否一致", same_result, same_result))

    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    if not same_result:
        raise SystemExit("结果校验失败")
    print("校验通过：两种实现得到的频繁项集及支持度计数完全一致。")


if __name__ == "__main__":
    main()
