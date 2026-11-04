# 实验三：HBase + Hadoop MapReduce PageRank + Spark PageRank

> 不包含 GitHub 上传或实验报告。代码面向 **Ubuntu 22.04、Hadoop 3.x 伪分布式**，HBase Java API 面向 **HBase 2.x**。

## 0. 请先确认服务与版本

```bash
java -version; javac -version
hadoop version | head -3
hdfs dfs -ls /
jps
command -v hbase && hbase version 2>&1 | head -5
command -v spark-submit && spark-submit --version 2>&1 | head -8
```

- Hadoop 需要 NameNode / DataNode，YARN 需要 ResourceManager / NodeManager。`jps` 用于检查。
- 没有 Hadoop 服务进程时，**先查配置，不要执行 `hdfs namenode -format`**。
- HBase 需要 HMaster 和 HRegionServer（单机伪分布式也可）。HBase 版本要与 Java/Hadoop 环境兼容。
- 用 Spark on YARN 时设 `HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop`。
- Hadoop 3.x + JDK 8/11 常用 Spark 3.5.x；Spark 4.x 需要 JDK 17 或更高，且旧 Hadoop YARN/JDK 组合要另外检查兼容性。不要随意覆盖原有 Java。

## 1. 解压并进入目录

```bash
unzip pagerank_lab.zip -d ~/workspace
cd ~/workspace/pagerank_lab
```

如果下载位置不同，按实际路径操作。

## 2. 第一部分：HBase Shell 操作

先确认 `hbase shell` 可连接成功。第一次运行：

```bash
hbase shell hbase/commands.hbase
```

覆盖列出表、查询/扫描、添加/删除列族、删除列、统计行数、清空表。**该脚本只使用 `lab_ops_shell` 临时表**，重复运行前应在 HBase Shell 里执行 `disable 'lab_ops_shell'` 和 `drop 'lab_ops_shell'`（注意：会删除该演示表数据）。

## 3. HBase Java API + 三张表数据录入

```bash
bash scripts/run_hbase_java.sh
```

涵盖题目指定 `createTable`、`addRecord`、`scanColumn`、`modifyData` 和 `deleteRow` 等方法，以及列族增删、行数统计、清空表、列出所有表。演示自动写入：

- `lab_student`：3 条，rowkey 为 `S_Name`
- `lab_course`：3 条，rowkey 为 `C_No`
- `lab_sc`：6 条，rowkey 为 `SC_Sno_SC_Cno`

**注意原题 Student 数据包含重复学号 `2015003`（Mary 和 Lisi）。代码保留原文数据，没有自行改为 2015002。**

此命令会重新创建上述 `lab_` 开头的演示表。请不要在这些表里保存重要数据。

## 4. MapReduce（10 次迭代）

数据 `data/graph.tsv` 格式：`页面<TAB>出链页面1,出链页面2`，末行 `H<TAB>` 是悬挂节点。

```bash
bash scripts/run_mr.sh
```

自动创建初始秩、上传 HDFS、运行 10 个 Hadoop Streaming MapReduce 作业，结果：

- HDFS: `/user/$USER/pagerank_lab/mr_iter_10/`
- 本地: `results/mr_result.txt`（题目要求的 `(...,0.0000000000)` 格式）

注意教学版 MapReduce **故意只使用 1 个 Reducer**，以便可靠地处理全局悬挂节点 PageRank；满足单机伪分布式实验但不适合超大图。真实大规模 PageRank 通常采用两阶段聚合或框架内置 graph API。

## 5. Spark（10 次迭代）

确保 `spark-submit` 可用且 YARN 进程在运行：

```bash
bash scripts/run_spark.sh
```

默认 `--master yarn --deploy-mode client`。如 YARN 未配置但 HDFS 可用，可以暂时先验证 Spark local 模式（不能算 Spark on YARN）：

```bash
SPARK_MASTER='local[2]' bash scripts/run_spark.sh
```

本地结果 `results/spark_result.txt`；会自动检查两种实现之间的最大 PR 差异。

## 6. 手动检查

```bash
cat results/mr_result.txt
cat results/spark_result.txt
python3 scripts/check_results.py results/mr_result.txt results/spark_result.txt
hdfs dfs -ls /user/"$(whoami)"/pagerank_lab
```

标准 PageRank 计算公式：

`PR_new(v)=(1-d)+d*(sum_{u -> v}(PR(u)/outdegree(u))+dangling_mass/N)`，`d=0.85`。

每个节点初始 PR=1，所以每次迭代后全图 PR 之和约等于节点总数 N。

## 7. 常见问题

- `Connection refused`: 检查 HDFS/YARN/HBase 进程与监听端口，不能只因为命令存在就断定服务可用。
- `ClassNotFoundException`: 检查 `hbase classpath` 和 HBase 是否为 2.x。
- `JAVA_HOME`: Hadoop/HBase/Spark 的 JAVA_HOME 可能需要分别配置，不要直接替换全局 JDK。
- `No space left on device`: Hadoop HDFS/YARN 临时目录及本机磁盘不足。
- `HDFS SafeMode`: 先检查 DataNode 和可用块，**不要格式化 NameNode**。

本地纯 Python 模拟 Hadoop Shuffle/Reducer 后，与独立 PageRank 公式校验的参考输出见 `results/example_expected.txt`。该结果**不是** Hadoop/Spark 服务上的真实运行截图或分布式作业日志；正式验收请在 Ubuntu 上执行上面的脚本。
