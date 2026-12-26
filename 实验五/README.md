# 实验五 网站日志分析与页面关联推荐系统

本项目围绕网站访问日志，完成日志清洗、列式存储、访问统计、图表展示与页面关联推荐。系统基于 **Apache Arrow、Parquet 和 Apriori** 实现，采用本地 Web 界面，适合在 macOS 上展示与复现。

## 功能概览

- **访问分析**：统计访问次数（PV）、独立 IP、会话数、HTTP 状态、热门页面、访问时段、浏览器和操作系统。
- **访问明细**：查看最近 200 条请求的时间、IP、页面、状态码、浏览器和操作系统，并按 IP、页面或状态筛选。
- **图表展示**：提供每日趋势、24 小时分布、浏览器分布及页面排行；规则表支持来源筛选和排序。
- **关联推荐**：按照会话统计商品页面的共同出现，计算支持度、置信度和提升度。
- **日志导入**：在网页中选择 `.log`、`.txt` 或 `.gz` 日志，完成分析并刷新图表。
- **数据处理**：有效记录按日期分区写入 Parquet；Arrow 分批扫描，SQLite 将会话排序信息保存在本地。

## 在 Mac 上运行

### 方式一：双击启动

1. 下载或克隆仓库，进入 `实验五` 文件夹。
2. 双击 **`启动.command`**。
3. 首次运行时脚本会检查 Python 和 PyArrow，按需创建 `.venv` 并安装依赖。浏览器自动打开后即可查看演示结果；终端窗口保持打开。
4. 查看完毕后，在终端按 `Control+C` 结束服务。

如果 macOS 提示脚本没有执行权限，在项目目录执行 `chmod +x 启动.command` 后重新双击。若 8080 端口已占用，可按下面的命令指定其他端口。

### 方式二：终端运行

环境要求：Python 3.9 及以上版本。项目自带模拟数据和一次分析结果。

```bash
cd "实验五"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/analyze.py
python src/serve.py --port 8080 --open
```

浏览器访问 <http://127.0.0.1:8080>。重新计算演示数据也可以运行 `./run_demo.sh`。

## 数据和指标口径

项目附带以固定随机种子生成的**模拟日志** `data/access_demo.log.gz`。其中有 42,287 条有效请求和 17 条用于检验解析的异常记录，时间范围为 2026-12-01 至 2026-12-14。每条有效日志包含来源 IP、访问时间、请求路径、状态码、返回字节数和 User-Agent。可运行 `python src/generate_demo.py` 重新生成数据。

- **PV**：成功解析的请求数。**独立 IP**：有效记录中的不同 IP 数，作为 UV 的近似指标。
- **错误率**：HTTP 4xx 和 5xx 请求数除以 PV；HTTP 3xx 在本实验中计入非错误请求。
- **会话**：同一 IP 的相邻请求间隔超过 30 分钟时，开始一个新会话。
- **关联页面集合**：每个会话中，状态为 2xx 或 3xx 的 `/product/` 路径去重后形成页面集合。
- **支持度** = 同时包含 A、B 的会话数 / 全部会话数；**置信度** = 同时包含 A、B 的会话数 / 包含 A 的会话数；**提升度** = 置信度 / B 在全部会话中的出现比例。

规则表示会话中的共同出现。默认最小支持度为 2.5%，最小置信度为 20%，最小提升度为 1.1。程序先筛选频繁一项集，再计数候选二项集并生成一项到一项的规则。

## 分析自己的日志

启动系统后，点击网页右上角的 **“导入日志并分析”**。程序支持常见的 Apache/Nginx Combined 格式和不含 User-Agent 的 Common 格式，也支持 gzip 压缩文件。页面默认接收 100 MB 以内的文件。

也可以在终端中指定路径和规则阈值：

```bash
python src/analyze.py --input /path/to/access.log --min-support 0.025 --min-confidence 0.2 --min-lift 1.1
```

每次运行在 `outputs/<时间戳>/` 下保存 Parquet、会话数据与结果；最新汇总写入 `outputs/latest_summary.json`。网页读取该汇总，刷新即可查看新结果。仓库中的 `web/data/summary.json` 保存演示结果。

## 结果示例

| 指标 | 演示结果 |
| --- | ---: |
| 有效请求 | 42,287 |
| 独立 IP | 600 |
| 会话 | 7,744 |
| HTTP 4xx/5xx | 1,140 |
| 错误率 | 2.70% |
| 满足阈值的关联规则 | 26 |

在 `speaker → smart-bulb` 这条规则中，共有 773 个会话同时包含两个页面，支持度为 9.98%，置信度为 66.75%，提升度为 6.51。

## 测试

```bash
python -m unittest discover -s tests -v
node tests/test_ui_logic.js
```

测试覆盖日志解析、gzip 输入、时区和会话边界、规则计算、结果保存以及本地服务导入流程。前端脚本另有数据绑定与交互逻辑测试。

## 文件结构

```text
实验五/
├── 启动.command            macOS 启动入口
├── requirements.txt       Python 依赖
├── src/                   数据生成、分析及本地服务
├── data/                  模拟日志
├── web/                   可视化页面与演示摘要
├── tests/                 处理和交互测试
├── docs/                  实验图表及报告生成脚本
└── 实验报告/              课程报告 PDF 和可编辑 Word
```

## 参考资料

1. Agrawal R, Srikant R. Fast Algorithms for Mining Association Rules. VLDB, 1994: 487–499. <https://www.vldb.org/conf/1994/P487.PDF>
2. Apache Arrow. Tabular Datasets. <https://arrow.apache.org/docs/python/dataset.html>
3. Apache Parquet. Overview. <https://parquet.apache.org/docs/overview/>

## 下一商品页预测

打开「页面关联推荐」查看时间留出测试。按完整时间跨度的 80% 切分，跨界会话剔除。每个会话只保留 2xx/3xx 商品页，合并相邻相同项，预测下一不同商品页。训练集热门榜按出现次数排序，排除当前页；一阶和二阶模型逐级插值，先验权重为 10。候选集合仅需包含热门前四和各阶已见后继：其余页面均按全局频次同比缩放，排除当前页后仍至少有三个热门候选优先。并列按路径升序。

运行 `python3 src/analyze.py`，在 outputs/latest_summary.json 的 evaluation 字段查看结果。演示数据共 1690 次预测，热门榜、一阶、二阶首位命中数分别为 431、1455、1455。数据生成器预设了商品搭配，结果用于检验模型能否还原这种规律。
