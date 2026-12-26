from pathlib import Path
import argparse
import json
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

root=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,default=root/'实验报告'/'实验五_数据分析系统实验报告.docx')
out=parser.parse_args().output
out.parent.mkdir(parents=True,exist_ok=True)
j=json.loads((root/'web/data/summary.json').read_text(encoding='utf-8'))
m=j['metrics'];meta=j['meta']
rule=next(r for r in j['association']['rules'] if r['source']=='/product/speaker' and r['target']=='/product/smart-bulb')
peak=max(j['hourly'],key=lambda x:x['count'])
detail=j['recent_requests'][0]

d=Document(); sec=d.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(2.15);sec.bottom_margin=Cm(2.05);sec.left_margin=Cm(2.15);sec.right_margin=Cm(2.15)
normal=d.styles['Normal'];normal.font.name='SimSun';normal._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体');normal.font.size=Pt(12)
normal.paragraph_format.line_spacing=1.25;normal.paragraph_format.space_before=Pt(0);normal.paragraph_format.space_after=Pt(0)
for name in ['Title','Heading 1','Heading 2']:
 st=d.styles[name];st.font.name='SimSun';st._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'宋体');st.font.color.rgb=RGBColor(0,0,0);st.font.size=Pt(12);st.font.bold=True
 st.paragraph_format.line_spacing=1.25;st.paragraph_format.space_before=Pt(5);st.paragraph_format.space_after=Pt(1)
 st.paragraph_format.keep_with_next=True

def para(text='', first=True, bold=False):
 p=d.add_paragraph();p.paragraph_format.first_line_indent=Cm(.74) if first else None
 r=p.add_run(text);r.bold=bold
 return p

def heading(text):return d.add_paragraph(text,style='Heading 1')
def link(paragraph, text, url):
 from docx.opc.constants import RELATIONSHIP_TYPE
 part=paragraph.part
 relation=part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
 hyperlink=OxmlElement('w:hyperlink');hyperlink.set(qn('r:id'),relation)
 run=OxmlElement('w:r');props=OxmlElement('w:rPr')
 fonts=OxmlElement('w:rFonts');fonts.set(qn('w:ascii'),'SimSun');fonts.set(qn('w:hAnsi'),'SimSun');fonts.set(qn('w:eastAsia'),'宋体');props.append(fonts)
 size=OxmlElement('w:sz');size.set(qn('w:val'),'24');props.append(size)
 color=OxmlElement('w:color');color.set(qn('w:val'),'205CAB');props.append(color)
 run.append(props);value=OxmlElement('w:t');value.text=text;run.append(value);hyperlink.append(run);paragraph._p.append(hyperlink)
def image(name, caption, width=15.8):
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(1);p.add_run().add_picture(str(root/'docs'/name),width=Cm(width))
 c=d.add_paragraph(caption);c.alignment=WD_ALIGN_PARAGRAPH.CENTER;c.paragraph_format.space_after=Pt(3)

def table(headers,rows,widths=None):
 t=d.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.style='Table Grid';t.autofit=False
 for i,h in enumerate(headers):t.rows[0].cells[i].text=str(h)
 for vals in rows:
  cells=t.add_row().cells
  for i,x in enumerate(vals):cells[i].text=str(x)
 for ri,row in enumerate(t.rows):
  for i,cell in enumerate(row.cells):
   cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   if widths:cell.width=Cm(widths[i])
   for p in cell.paragraphs:
    p.paragraph_format.line_spacing=1.25;p.paragraph_format.space_after=Pt(0)
    for r in p.runs:
     r.font.name='SimSun';r._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'宋体');r.font.size=Pt(12)
     if ri==0:r.bold=True
   if ri==0:
    tcPr=cell._tc.get_or_add_tcPr();shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'F0F2F4');tcPr.append(shade)
 return t

def page():d.add_page_break()
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=footer.add_run('第 ');r.font.size=Pt(10)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
r=footer.add_run(' 页');r.font.size=Pt(10)

p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(4)
r=p.add_run('计算机科学与技术学院 大数据管理与分析课程实验报告');r.bold=True
p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(7)
r=p.add_run('实验五 数据分析系统的设计与实现');r.bold=True
para('实验题目：网站日志分析与页面关联推荐系统',False)
para('姓名：__________   学号：________________   班级：__________',False)
para('日期：2026 年 12 月 26 日    Email：______________________',False)
p=para('代码仓库：',False)
link(p,'github.com/CURRY1357/data_analysis/实验五','https://github.com/CURRY1357/data_analysis/tree/main/%E5%AE%9E%E9%AA%8C%E4%BA%94')
heading('一 实验目的')
para('浏览音箱的访客也常看智能灯泡。如果刚打开音箱页，下一步就该推荐灯泡吗？我先用关联规则找出经常一起出现的商品，再按访问顺序预测下一页，用后几天的日志检验预测结果。')
heading('二 实验环境与数据')
para('目标运行设备为 MacBook Air（macOS），支持 Python 3.9 及以上版本。样例数据的计算验证使用 Python 3.12.16、Apache Arrow 25.0.1 和 SQLite 3.55.0。图形界面采用 HTML、CSS 和 JavaScript，本地服务使用 Python 标准库。')
para('数据由程序按固定随机种子生成，模拟 2026 年 12 月 1 日至 14 日的网站访问。原始文件共 42,304 行，其中有效记录 42,287 行，异常测试行 17 行。字段包括 IP、时间、请求路径、状态码、返回字节数和 User-Agent。')
heading('三 系统设计')
para('系统按“日志解析、列式存储、统计分析、规则挖掘和前端展示”组织，处理流程如图 1。日志先写入按日期分区的 Parquet 文件，Arrow 分批读取并计算各项统计；另外使用 SQLite 对 IP 与时间排序，构造会话并挖掘页面关联。')
image('system_flow.png','图 1 系统处理流程',15.9)

page();heading('四 实验原理与方法')
para('1. 访问统计：PV 是成功解析的请求数；不同来源 IP 数量作为 UV 的近似。错误率以状态码为 4xx 或 5xx 的请求数除以 PV。访问时间按日志记录中的时区解析，页面路径统计时移除查询参数。')
para('2. 会话划分：先按 IP 与请求时间排序；同一 IP 的相邻两条请求间隔超过 30 分钟时，划为新会话。挖掘关联规则时，每个商品页在同一会话内只计一次；规则挖掘只使用状态码为 2xx 或 3xx 的 /product/ 页面。所有会话均计入支持度分母。')
para('3. Apriori 二项集挖掘：首先统计每个页面出现的会话数，筛选满足最小支持度的频繁 1 项集；再在各会话中对保留页面生成候选 2 项集，统计共同出现次数。根据 Apriori 性质，不频繁页面不可能属于满足同一支持度阈值的频繁二项集。')
para('设 N 为会话总数，n(A) 为包含页面 A 的会话数，n(A∩B) 为同时包含 A、B 的会话数，则：',False)
para('支持度 support(A→B) = n(A∩B) / N',False)
para('置信度 confidence(A→B) = n(A∩B) / n(A)',False)
para('提升度 lift(A→B) = confidence(A→B) / [n(B) / N]',False)
para('本实验设置最小支持度 2.5%、最小置信度 20%、最小提升度 1.1。挖掘结果是一项到一项的规则，反映页面在同一会话中的共同出现情况。')
heading('五 实验步骤')
para('（1）生成模拟访问日志；按 combined 日志格式解析时间、IP、路径和状态码，跳过格式不符合要求的行。',False)
para('（2）将有效记录分批写入按日期分区的 Parquet 文件；使用 Arrow 批量扫描并统计页面、时段、状态码、浏览器和操作系统。',False)
para('（3）通过 SQLite 建立 IP、时间索引并划分会话；筛选频繁项集，计算关联规则及其评价指标。',False)
para('（4）启动本地网页服务，展示指标、图表、访问明细和规则；支持日志导入与筛选。macOS 下可双击启动脚本。',False)
para('主要执行命令：',False)
for line in ['python3 -m pip install -r requirements.txt','python3 src/analyze.py','python3 src/serve.py --open']:
 p=para(line,False);p.paragraph_format.left_indent=Cm(.4)

page();heading('六 实验结果与分析')
para('表 1 汇总了两周的请求。这里的 600 个 IP 代表来源地址，几个人共用一个出口时，系统只能看到一个地址。',True)
rows=[['有效请求 PV',f"{m['pv']:,}"],['独立 IP 数',f"{m['uv_ip']:,}"],['按 IP 重建的会话数',f"{m['sessions']:,}"],['4xx 与 5xx 请求数',f"{m['errors_4xx_5xx']:,}"],['请求错误率',f"{m['error_rate']*100:.2f}%"],['满足阈值的关联规则',str(len(j['association']['rules']))]]
table(['指标','结果'],rows,[10.5,6.0])
para('程序生成 8,000 次模拟访问过程；依据 IP 和 30 分钟间隔重新划分后得到 7,744 个会话。两者不完全一致，因为同一 IP 的相近访问过程可能被合并。',True)
image('analysis_charts.png','图 2 每日访问趋势及 24 小时访问分布',16.0)
para(f"各日期同一时段汇总后，{peak['hour']:02d}:00—{peak['hour']+1:02d}:00 的访问最多，共 {peak['count']:,} 次。该分布与模拟数据的时段设置相吻合。",True)
para(f"访问明细记录示例：{detail['time']}，来源 {detail['ip']}，访问 {detail['path']}，状态码 {detail['status']}，浏览器 {detail['browser']}，系统 {detail['os']}。",True)

page();heading('七 页面关联推荐结果')
para(f"按阈值筛选后得到 {len(j['association']['rules'])} 条规则。图 3 给出部分规则的置信度和提升度；规则中的 A→B 表示在包含 A 的会话中，统计包含 B 的比例。",True)
image('association_rules.png','图 3 关联规则示例，基于模拟会话计算',15.8)
para('以 speaker → smart-bulb 为例，包含 speaker 的会话有 1,158 个，包含 smart-bulb 的会话有 794 个，同时包含二者的会话有 773 个，全部会话共 7,744 个：')
para(f"支持度 = 773 / 7,744 = {rule['support']*100:.2f}%",False)
para(f"置信度 = 773 / 1,158 = {rule['confidence']*100:.2f}%",False)
para(f"提升度 = (773 / 1,158) / (794 / 7,744) = {rule['lift']:.2f}",False)
para('这说明在模拟数据中，包含 speaker 的会话也包含 smart-bulb 的比例约为 66.75%，高于 smart-bulb 在全部会话中的出现比例。模拟过程本身设计了商品与配件的共现倾向，因此结果主要用于验证程序能够找回设定的关联。')
heading('八 验证与问题处理')
para('针对日志解析、gzip 输入、IPv6、30 分钟会话边界、去重和规则计算编写测试，并检查本地服务的日志导入流程，含时间切分检查在内的 7 项 Python 测试通过。前端数据绑定、页面切换、筛选和导入回调通过模拟 DOM 测试。')

page();heading('九 下一商品页预测：多看一步有用吗？')
para('同样是音箱和灯泡，先看灯泡、再看音箱也会给上一页的规则贡献一次计数。为了判断先后顺序，我重新读取按时间排列的会话，只保留状态码为 2xx 或 3xx 的商品页。连续刷新同一页只算一次，A、B、A 则保留两次转移。')
para('我在日志时间跨度的 80% 处切分数据，即北京时间 12 月 12 日 04:46:31。至少有一次转移的会话中，切分前有 4,568 个，切分后有 1,279 个，跨界的有 0 个。测试时逐步给出已访问的页面，模型参数保持固定。')
heading('模型与计分方法')
para('热门榜按训练集中商品页的出现次数排序，去掉当前页。一阶模型看当前页，二阶模型再往前看一页。记 h 为已知的末尾一页或两页，C(h,b) 为它后面出现 b 的次数，C(h) 为从 h 出发的转移总数。')
para('P(b | h) = [C(h,b) + 10 × P低阶(b)] / [C(h) + 10]',False)
para('一阶以热门榜的频率为先验，二阶以一阶概率为先验。权重固定为 10。某段历史只出现过两次时，这两次观测只占 2/12；从未出现时，直接沿用低阶结果。')
para('表 2 以 1,690 次预测为分母。首位和前三命中率分别看目标页是否排在第一位和前三位。MRR@3 对前三名依次计 1、1/2、1/3 分，其余计 0 分，再取平均。')
e=j['evaluation'];n=e['samples']
table(['模型','首位命中率','前三命中率','MRR@3'],[[r['name'],f"{r['hit1']/n:.2%}",f"{r['hit3']/n:.2%}",f"{r['mrr']:.5f}"] for r in e['rows']],[5,4,4,3.5])
para('首位推荐中，热门榜命中 431 次，一阶模型命中 1,455 次，多命中 1,024 次。两种马尔可夫模型都在前三位命中 1,661 次。只有 409 次预测能查到训练集中有后续转移记录的两页历史，二阶插值仅使平均倒数排名增加约 0.00020。')
page();heading('十 问题与解答')
para('1. 为什么把 8,000 次模拟访问还原成了 7,744 个会话？',False,True)
para('生成器按访问过程写日志，分析程序只看 IP 和时间。同一个 IP 在半小时内再次进入网站，程序会把两段记录连起来。实际部署时，可用匿名会话标识核对合并情况。')
para('2. 置信度 66.75% 能直接当作下一页命中率吗？',False,True)
para('不能。它的分母是看过音箱的 1,158 个会话，分子是其中也看过灯泡的 773 个会话。即使灯泡出现在音箱之前，分子也会加一。下一页预测只认紧接着出现的那个商品页。')
para('3. 如何检查训练时是否混入了测试数据？',False,True)
para('我构造了三个会话：训练段只有 A、B，另一个会话跨过切分点，测试段依次访问 A、A、C、D。合并重复页后应产生两次预测。C 和 D 在训练时都没出现过，三个模型的前三命中数都应为零。测试结果与预期一致。')
heading('十一 结论与体会')
para('我在处理重复访问时发现，同一份日志需要保留两种记录。把每个会话存成集合，很适合统计商品搭配，却会把 A、B、A 和 A、B 变成相同的记录。保留序列后，我才能单独检验从 B 返回 A 的那一步。')
para('就这批样例而言，我会用一阶模型给出推荐顺序，把关联规则留给商品搭配分析。二阶模型要多维护一张转移表，首位命中数却没有增加。生成器预设了商品搭配，换成真实日志后，还需要按相同的时间切分方法重新评估。')
heading('参考资料')
para('[1] Agrawal R, Srikant R. Fast Algorithms for Mining Association Rules. VLDB, 1994: 487–499. https://www.vldb.org/conf/1994/P487.PDF',False)
para('[2] Apache Arrow. Tabular Datasets. https://arrow.apache.org/docs/python/dataset.html',False)
para('[3] Apache Parquet. Overview. https://parquet.apache.org/docs/overview/',False)

d.save(out)
print(out)
