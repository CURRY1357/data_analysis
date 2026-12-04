"""设问二：使用单进程实现 Apriori 频繁项集挖掘。"""

from common import DATA_FILE, MIN_SUPPORT, RESULT_DIR, load_transactions, run_serial, save_json


if __name__ == "__main__":
    transactions = load_transactions(DATA_FILE)
    result = run_serial(transactions, MIN_SUPPORT)
    output_file = RESULT_DIR / "serial_results.json"
    save_json(result, output_file)
    print(f"串行挖掘完成，频繁项集数量：{len(result['frequent_itemsets'])}")
    print(f"运行时间：{result['elapsed_seconds']:.6f} 秒")
    print(f"结果文件：{output_file}")
