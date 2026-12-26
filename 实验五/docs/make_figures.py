#!/usr/bin/env python3
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

root=Path(__file__).resolve().parent.parent
j=json.loads((root/'web/data/summary.json').read_text(encoding='utf-8'))
font_paths = [Path('/System/Library/Fonts/Supplemental/Songti.ttc'),
              Path('/System/Library/Fonts/PingFang.ttc'),
              Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')]
font_path = next((p for p in font_paths if p.exists()), None)
font = fm.FontProperties(fname=str(font_path)) if font_path else fm.FontProperties(family=['Songti SC','PingFang SC','Noto Sans CJK SC','DejaVu Sans'])
plt.rcParams['axes.unicode_minus']=False
blue='#3478d4'; navy='#20394e'; muted='#61778a'; grid='#e9eff4'
fig,ax=plt.subplots(1,2,figsize=(8.2,3.5),dpi=180)
for a in ax:
 a.set_facecolor('white');a.spines[['top','right']].set_visible(False)
 a.spines[['left','bottom']].set_color('#dce4ec');a.tick_params(colors=muted,labelsize=9)
 a.grid(axis='y',color=grid,lw=.7,zorder=0)
days=j['daily'];ax[0].plot(range(len(days)),[x['count'] for x in days],color=blue,lw=2,marker='o',markersize=3,zorder=2)
ax[0].fill_between(range(len(days)),[x['count'] for x in days],alpha=.08,color=blue)
ax[0].set_ylim(0, max(x['count'] for x in days)*1.2)
ax[0].set_xticks(range(0,len(days),3),[x['date'][5:] for x in days[::3]])
ax[0].set_title('每日访问量',fontproperties=font,fontsize=12,loc='left',color=navy)
h=j['hourly'];peak=max(h,key=lambda x:x['count'])['hour']
ax[1].bar([x['hour'] for x in h],[x['count'] for x in h],color=['#1a56a3' if x['hour']==peak else '#91b8ed' for x in h],width=.7,zorder=2)
ax[1].set_xticks(range(0,24,3));ax[1].set_title('24 小时访问量',fontproperties=font,fontsize=12,loc='left',color=navy)
fig.tight_layout();fig.savefig(root/'docs/analysis_charts.png',bbox_inches='tight',facecolor='white');plt.close(fig)
rs=[r for r in j['association']['rules'] if r['source'] in ['/product/speaker','/product/camera','/product/laptop','/product/phone']]
rs=sorted(rs,key=lambda x:-x['lift'])[:6][::-1]
fig,ax=plt.subplots(figsize=(7.2,3.2),dpi=180)
labels=[r['source'].replace('/product/','')+' → '+r['target'].replace('/product/','') for r in rs]
ax.barh(labels,[100*r['confidence'] for r in rs],height=.58,color='#397bd8')
for i,r in enumerate(rs):ax.text(r['confidence']*100+1,i,f"{r['confidence']*100:.1f}%  lift {r['lift']:.2f}×",va='center',fontsize=8,color=navy)
ax.set_xlim(0,125);ax.set_xlabel('置信度（%）',fontproperties=font,fontsize=10)
ax.set_title('页面关联规则示例',fontproperties=font,fontsize=12,loc='left',color=navy)
ax.spines[['top','right']].set_visible(False);ax.spines[['left','bottom']].set_color('#dce4ec');ax.tick_params(labelsize=8.5,colors=muted);ax.grid(axis='x',color=grid,zorder=0);ax.set_axisbelow(True)
fig.tight_layout();fig.savefig(root/'docs/association_rules.png',bbox_inches='tight',facecolor='white');plt.close(fig)
fig, ax=plt.subplots(figsize=(7.2,1.6),dpi=180)
ax.set_xlim(0,12);ax.set_ylim(0,2);ax.axis('off')
boxes=[('访问日志','模拟 / 真实日志'),('解析与清洗','过滤异常、提取字段'),('Arrow + Parquet','分区与分批统计'),('会话与规则','排序 + Apriori'),('图形展示','指标与推荐')]
for i,(title,sub) in enumerate(boxes):
 x=.12+i*2.4
 ax.add_patch(FancyBboxPatch((x,.48),2.08,1.02,boxstyle='round,pad=0.06,rounding_size=.13',fc='#eef4fd',ec='#bbd3f3',lw=1))
 ax.text(x+1.04,1.16,title,fontproperties=font,ha='center',va='center',fontsize=10,color='#203b58')
 ax.text(x+1.04,.80,sub,fontproperties=font,ha='center',va='center',fontsize=7,color='#5e7790')
 if i<4: ax.add_patch(FancyArrowPatch((x+2.18,.99),(x+2.38,.99),arrowstyle='-|>',mutation_scale=10,color='#6a94ca',lw=1.2))
fig.tight_layout();fig.savefig(root/'docs/system_flow.png',bbox_inches='tight',facecolor='white');plt.close(fig)
print('Generated three figures from actual summary.')
