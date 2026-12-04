"""实验四的公共函数：数据读取、Apriori 以及结果保存。"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from pathlib import Path
from typing import Callable, Iterable


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RESULT_DIR = ROOT / "results"
DATA_FILE = DATA_DIR / "transactions.csv"
META_FILE = DATA_DIR / "dataset_info.json"

MIN_SUPPORT = 0.08
RANDOM_SEED = 202604
TRANSACTION_COUNT = 4000


# 商品名称使用中文，报告中查看输出时比较直观。
PATTERNS = (
    (0.30, ("牛奶", "面包", "鸡蛋")),
    (0.22, ("咖啡", "面包", "饼干")),
    (0.18, ("苹果", "香蕉", "果汁")),
    (0.15, ("方便面", "火腿", "可乐")),
    (0.10, ("牛奶", "奶酪", "面包")),
)
BACKGROUND_ITEMS = (
    "纸巾",
    "牙膏",
    "洗发水",
    "矿泉水",
    "食用油",
    "大米",
    "盐",
)


def generate_transactions(
    output_file: Path = DATA_FILE,
    meta_file: Path = META_FILE,
    count: int = TRANSACTION_COUNT,
    seed: int = RANDOM_SEED,
) -> list[set[str]]:
    """生成可重复的购物篮数据，并保存为 CSV。"""
    rng = random.Random(seed)
    transactions: list[set[str]] = []

    for _ in range(count):
        basket: set[str] = set()
        choice = rng.random()
        accumulated = 0.0
        for probability, pattern in PATTERNS:
            accumulated += probability
            if choice < accumulated:
                basket.update(pattern)
                break

        for item in BACKGROUND_ITEMS:
            if rng.random() < 0.025:
                basket.add(item)

        if not basket:
            basket.add(rng.choice(("矿泉水", "纸巾")))
        transactions.append(basket)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("transaction_id", "items"))
        for transaction_id, basket in enumerate(transactions, start=1):
            writer.writerow((transaction_id, "|".join(sorted(basket))))

    metadata = {
        "transaction_count": count,
        "random_seed": seed,
        "item_count": len(set().union(*transactions)),
        "source": "程序生成的模拟购物篮数据",
        "format": "每行一条交易，items 列中的商品使用 | 分隔",
    }
    with meta_file.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)
    return transactions


def load_transactions(input_file: Path = DATA_FILE) -> list[set[str]]:
    """读取 q1 生成的交易数据。"""
    transactions: list[set[str]] = []
    with input_file.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            items = row["items"].split("|")
            transactions.append(set(items))
    return transactions


def _serial_count(
    transactions: list[set[str]], candidates: list[tuple[str, ...]]
) -> dict[tuple[str, ...], int]:
    counts = {candidate: 0 for candidate in candidates}
    for transaction in transactions:
        for candidate in candidates:
            if set(candidate).issubset(transaction):
                counts[candidate] += 1
    return counts



def _make_candidates(previous: list[tuple[str, ...]]) -> list[tuple[str, ...]]:
    """根据上一层频繁项集连接并剪枝，生成下一层候选项集。"""
    if not previous:
        return []
    itemset_size = len(previous[0]) + 1
    previous_set = set(previous)
    candidates: set[tuple[str, ...]] = set()

    for left_index, left in enumerate(previous):
        for right in previous[left_index + 1 :]:
            if left[:-1] != right[:-1]:
                continue
            candidate = tuple(sorted(set(left) | set(right)))
            if len(candidate) != itemset_size:
                continue
            subsets = (
                candidate[:removed] + candidate[removed + 1 :]
                for removed in range(itemset_size)
            )
            if all(subset in previous_set for subset in subsets):
                candidates.add(candidate)
    return sorted(candidates)


def _initial_candidates(transactions: list[set[str]]) -> list[tuple[str, ...]]:
    items = sorted(set().union(*transactions))
    return [(item,) for item in items]


def apriori(
    transactions: list[set[str]],
    min_support: float,
    counter: Callable[[list[set[str]], list[tuple[str, ...]]], dict[tuple[str, ...], int]],
) -> tuple[list[dict], list[dict]]:
    """返回所有频繁项集及每一层的候选数量。"""
    if not transactions:
        return [], []
    minimum_count = math.ceil(len(transactions) * min_support - 1e-12)
    candidates = _initial_candidates(transactions)
    frequent_itemsets: list[dict] = []
    level_summary: list[dict] = []

    while candidates:
        counts = counter(transactions, candidates)
        frequent = [
            candidate
            for candidate in candidates
            if counts[candidate] >= minimum_count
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

    frequent_itemsets.sort(key=lambda row: (len(row["items"]), row["items"]))
    return frequent_itemsets, level_summary


def run_serial(
    transactions: list[set[str]], min_support: float = MIN_SUPPORT
) -> dict:
    start = time.perf_counter()
    frequent, levels = apriori(transactions, min_support, _serial_count)
    elapsed = time.perf_counter() - start
    return {
        "algorithm": "Apriori",
        "mode": "serial",
        "transaction_count": len(transactions),
        "min_support": min_support,
        "frequent_itemsets": frequent,
        "levels": levels,
        "elapsed_seconds": round(elapsed, 6),
    }



def save_json(data: dict, output_file: Path) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
