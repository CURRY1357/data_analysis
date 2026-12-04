# 实验四 并行化数据挖掘算法设计

本实验选择购物篮数据上的 Apriori 频繁项集挖掘，分别实现串行版本和Spark 并行版本，并检查两种实现的输出是否一致。

## 文件说明

- `01_数据集准备.py`：设问一，生成固定随机种子的交易数据。
- `02_Apriori串行实现.py`：设问二，运行单进程 Apriori。
- `03_Apriori并行实现.py`：设问三，把交易记录放入 Spark RDD，各分区并行统计候选项集支持度。
- `04_结果对比与正确性验证.py`：设问四，比较运行时间并逐项核对结果。
- `common.py`：公共的数据读取、Apriori、结果保存函数。
- `data/`：生成后的数据和数据说明。
- `results/`：运行结果。

## 运行方法

在本目录中依次执行：

```bash
python3 01_数据集准备.py
python3 02_Apriori串行实现.py
PYSPARK_PYTHON=/usr/bin/python3 PYSPARK_DRIVER_PYTHON=/usr/bin/python3 /home/hadoop/software/spark-3.5.9/bin/spark-submit --master 'local[4]' 03_Apriori并行实现.py --workers 4
python3 04_结果对比与正确性验证.py --workers 4
```

串行程序只使用 Python 标准库。Spark 运行时使用系统已有的 Python 3.10，避免当前默认 Python 3.14 与 Spark 3.5.9 的序列化组件不兼容。并行程序的 `--workers` 可以根据电脑的 CPU 核数调整。

## 实验设置

- 交易记录数：4000
- 随机种子：202604
- 最小支持度：0.08
- 算法：Apriori
- 并行方式：Spark RDD 分区，各分区独立统计候选项集，reduceByKey 汇总计数
