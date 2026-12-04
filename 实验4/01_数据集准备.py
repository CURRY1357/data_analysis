"""设问一：准备实验数据集。"""

from common import DATA_FILE, META_FILE, TRANSACTION_COUNT, RANDOM_SEED, generate_transactions


if __name__ == "__main__":
    transactions = generate_transactions()
    print(f"已生成 {len(transactions)} 条交易记录")
    print(f"数据文件：{DATA_FILE}")
    print(f"数据说明：{META_FILE}")
    print(f"随机种子：{RANDOM_SEED}，数据规模：{TRANSACTION_COUNT}")
