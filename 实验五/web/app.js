'use strict';
const $ = (id) => document.getElementById(id);
const number = (n) => new Intl.NumberFormat('zh-CN').format(n);
const pct = (x, n = 1) => `${(100 * x).toFixed(n)}%`;
const palette = ['#3679df', '#72a5ee', '#53b6ac', '#f2b765', '#a992d6', '#a8bacb'];
const ns = 'http://www.w3.org/2000/svg';
function svg(tag, attrs = {}, text) { const n = document.createElementNS(ns, tag); for (const [k,v] of Object.entries(attrs)) n.setAttribute(k,v); if(text !== undefined) n.textContent=text; return n; }
function put(id, value){$(id).textContent=value;}
function node(tag, text, cls) {const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function plotLine(target, rows) {
  const w=720,h=225,L=42,R=16,T=16,B=32, max=Math.max(...rows.map(x=>x.count),1)*1.12;
  const s=svg('svg',{viewBox:`0 0 ${w} ${h}`,role:'img','aria-label':'每日访问量趋势图'});
  for(let i=0;i<=4;i++){const y=T+(h-T-B)*i/4;s.append(svg('line',{x1:L,y1:y,x2:w-R,y2:y,stroke:'#edf2f8'}));s.append(svg('text',{x:L-7,y:y+4,'text-anchor':'end',fill:'#98a9b8','font-size':'10'},number(Math.round(max*(1-i/4)))));}
  const pts=rows.map((d,i)=>[L+(w-L-R)*(rows.length===1?.5:i/(rows.length-1)),T+(h-T-B)*(1-d.count/max)]);
  if(pts.length){let area=`M ${pts[0][0]} ${h-B} `+pts.map(([x,y])=>`L ${x} ${y}`).join(' ')+` L ${pts[pts.length-1][0]} ${h-B} Z`;s.append(svg('path',{d:area,fill:'#eaf2ff'}));s.append(svg('polyline',{points:pts.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#397be0','stroke-width':'2.5','stroke-linejoin':'round'}));}
  const step=Math.max(1,Math.ceil(rows.length/7));
  rows.forEach((d,i)=>{const [x,y]=pts[i];const c=svg('circle',{cx:x,cy:y,r:3.5,fill:'#fff',stroke:'#397be0','stroke-width':'2'});c.append(svg('title',{},`${d.date}: ${number(d.count)} 次`));s.append(c);if(i%step===0 || i===rows.length-1)s.append(svg('text',{x,y:h-9,'text-anchor':'middle',fill:'#98a9b8','font-size':'10'},d.date.slice(5)));});
  $(target).replaceChildren(s);
}
function plotHours(target,rows) {
  const w=620,h=205,L=35,R=10,T=12,B=30,max=Math.max(...rows.map(x=>x.count),1)*1.12;
  const s=svg('svg',{viewBox:`0 0 ${w} ${h}`,role:'img','aria-label':'24小时访问分布图'});
  for(let i=0;i<=3;i++){const y=T+(h-T-B)*i/3;s.append(svg('line',{x1:L,y1:y,x2:w-R,y2:y,stroke:'#edf2f8'}));s.append(svg('text',{x:L-6,y:y+4,'text-anchor':'end',fill:'#98a9b8','font-size':'10'},number(Math.round(max*(1-i/3)))));}
  const slot=(w-L-R)/24;let peak=rows.reduce((a,b)=>a.count>=b.count?a:b);
  rows.forEach(d=>{let height=(h-T-B)*d.count/max,x=L+d.hour*slot+slot*.15,y=h-B-height;const rect=svg('rect',{x,y,width:slot*.7,height,rx:'2',fill:d.hour===peak.hour?'#2765c9':'#a5c6f7'});rect.append(svg('title',{},`${String(d.hour).padStart(2,'0')}:00 ${number(d.count)} 次`));s.append(rect);if(d.hour%3===0)s.append(svg('text',{x:x+slot*.35,y:h-9,'text-anchor':'middle',fill:'#98a9b8','font-size':'10'},String(d.hour).padStart(2,'0')));});
  $(target).replaceChildren(s);put('peak-hour',`峰值 ${String(peak.hour).padStart(2,'0')}:00`);
}
function renderDonut(id,legendId,items,total){
 const s=svg('svg',{viewBox:'0 0 160 160',role:'img','aria-label':'浏览器分布环形图'});s.append(svg('circle',{cx:80,cy:80,r:59,fill:'none',stroke:'#edf2f8','stroke-width':'15'}));let offset=0;
 items.forEach((d,i)=>{const share=d.count/total;const c=svg('circle',{cx:80,cy:80,r:59,fill:'none',stroke:palette[i%palette.length],'stroke-width':'15',pathLength:'100','stroke-dasharray':`${share*100} ${100-share*100}`,'stroke-dashoffset':-offset,transform:'rotate(-90 80 80)'});c.append(svg('title',{},`${d.name} ${pct(share)}`));s.append(c);offset+=share*100;});
 s.append(svg('text',{x:80,y:76,'text-anchor':'middle',fill:'#273f56','font-size':'19','font-weight':'700'},number(total)));s.append(svg('text',{x:80,y:95,'text-anchor':'middle',fill:'#9aabb9','font-size':'10'},'总请求'));$(id).replaceChildren(s);
 const legend=$(legendId);legend.replaceChildren();items.forEach((d,i)=>{const row=node('div',undefined,'legend-row'),dot=node('i');dot.style.background=palette[i%palette.length];row.append(dot,node('span',d.name),node('strong',pct(d.count/total)));legend.append(row);});
}
function ranks(id,items){const root=$(id);root.replaceChildren();const max=items[0]?.count||1;items.forEach(d=>{const row=node('div',undefined,'rank-item');const name=node('span',d.name,'rank-name');name.title=d.name;const track=node('div',undefined,'rank-track'),fill=node('div',undefined,'rank-fill');fill.style.width=`${d.count/max*100}%`;track.append(fill);row.append(name,track,node('span',number(d.count),'rank-count'));root.append(row);});}
function fillIps(items,pv){const tbody=$('ips');tbody.replaceChildren();items.forEach((row,i)=>{const tr=node('tr');[String(i+1).padStart(2,'0'),row.name,number(row.count),pct(row.count/pv,2)].forEach(x=>tr.append(node('td',x)));tbody.append(tr);});}
let allRules=[],recentRequests=[],sortKey='lift';
function fillRequests(){const tbody=$('request-rows');tbody.replaceChildren();const search=$('request-search').value.trim().toLowerCase(),group=$('request-status').value;
 const matches=recentRequests.filter(r=>(!search||r.ip.toLowerCase().includes(search)||r.path.toLowerCase().includes(search))&&(!group||String(r.status).startsWith(group)));
 matches.forEach(r=>{const tr=node('tr');[r.time,r.ip,r.path,String(r.status),r.browser,r.os].forEach((x,i)=>{const td=node('td',x);if(i===3)td.className=r.status>=400?'status-error':'status-good';tr.append(td);});tbody.append(tr);});$('no-requests').hidden=matches.length>0;}
function fillRules(){const tbody=$('rule-rows');tbody.replaceChildren();const selected=$('source-select').value;let rules=allRules.filter(r=>!selected||r.source===selected);rules.sort((a,b)=>b[sortKey]-a[sortKey]||b.confidence-a.confidence||a.source.localeCompare(b.source));
 rules.forEach(r=>{const tr=node('tr');[r.source,r.target,pct(r.support,2),pct(r.confidence,1),`${r.lift.toFixed(2)}×`,number(r.joint_sessions)].forEach(x=>tr.append(node('td',x)));tbody.append(tr);});$('no-rules').hidden=rules.length>0;}
function switchView(name){document.querySelectorAll('.view').forEach(e=>e.classList.toggle('active',e.id===name));document.querySelectorAll('.nav-item').forEach(e=>e.classList.toggle('active',e.dataset.view===name));let title={overview:['网站访问分析','从访问记录到页面推荐，理解数据背后的浏览行为。','访问总览'],requests:['访问明细','查看每条请求的时间、来源、页面及状态。','访问明细'],rules:['页面关联推荐','基于会话中的共同浏览挖掘可解释推荐。','页面关联推荐'],details:['数据口径与方法','了解指标定义、处理流程和适用范围。','数据口径']}[name];put('page-title',title[0]);put('page-description',title[1]);put('breadcrumb',title[2]);history.replaceState(null,'',`#${name}`);window.scrollTo(0,0);}
document.querySelectorAll('.nav-item').forEach(b=>b.addEventListener('click',()=>switchView(b.dataset.view)));
document.querySelectorAll('[data-sort]').forEach(b=>b.addEventListener('click',()=>{sortKey=b.dataset.sort;fillRules();}));$('source-select').addEventListener('change',fillRules);
$('request-search').addEventListener('input',fillRequests);$('request-status').addEventListener('change',fillRequests);
function render(data){
 const e=data.evaluation, body=$('evaluation');
 body.replaceChildren();
 put('sample-size',e ? '训练会话 '+e.train+' · 测试会话 '+e.test+' · 预测次数 '+e.samples : '缺少可用于训练或测试的商品页转移');
 for(const r of e?.rows || []){
   const tr=node('tr');
   const rate=n=>(100*n/e.samples).toFixed(2)+'%';
   for(const v of [r.name,rate(r.hit1),rate(r.hit3),r.mrr.toFixed(5)]) tr.append(node('td',v));
   body.append(tr);
 }
 const m=data.metrics, meta=data.meta, a=data.association;
 put('dataset-tag',meta.source_label);put('date-range',`${meta.date_start} 至 ${meta.date_end} · 按日志记录时区`);
 put('pv',number(m.pv));put('uv',number(m.uv_ip));put('sessions',number(m.sessions));put('error-rate',pct(m.error_rate,2));
 plotLine('daily-chart',data.daily);plotHours('hour-chart',data.hourly);renderDonut('browser-donut','browser-legend',data.browsers,m.pv);ranks('pages',data.top_pages.slice(0,7));ranks('statuses',data.status_codes);ranks('systems',data.systems);fillIps(data.top_ips||[],m.pv);
 allRules=a.rules;recentRequests=data.recent_requests||[];fillRequests();put('rule-count',number(allRules.length));put('support',pct(a.min_support,1));put('confidence',pct(a.min_confidence,0));put('lift',`${a.min_lift.toFixed(1)}×`);
 $('source-select').replaceChildren(node('option','全部来源'));
 $('source-select').children[0].value='';
 [...new Set(allRules.map(r=>r.source))].sort().forEach(x=>$('source-select').append(node('option',x)));
 fillRules();put('data-source',`数据来源：${meta.source_label}；输入文件：${meta.input_file}。`);
 put('meta-info',`本次处理：${number(meta.total_lines)} 行，解析成功 ${number(meta.valid_lines)} 行，异常 ${number(meta.invalid_lines)} 行；${meta.engine}，Arrow ${meta.arrow_version}。`);
}
fetch('/api/summary',{cache:'no-store'}).then(r=>{if(!r.ok)throw new Error(`HTTP ${r.status}`);return r.json();}).then(data=>{
 render(data);let hash=location.hash.slice(1);if(['overview','requests','rules','details'].includes(hash))switchView(hash);
}).catch(err=>{const e=$('error');e.hidden=false;e.textContent=`无法加载分析结果：${err.message}。请先运行分析脚本，然后通过 python src/serve.py 启动服务。`;});
$('import-button').addEventListener('click',()=>$('log-file').click());
$('log-file').addEventListener('change',async event=>{
 const file=event.target.files && event.target.files[0];event.target.value='';if(!file)return;
 const status=$('import-status'),button=$('import-button');status.className='import-status';
 if(file.size>100*1024*1024){status.className='import-status failure';status.textContent='请选择 100 MB 以内的日志文件。';return;}
 status.textContent=`正在分析 ${file.name}，请稍候……`;button.disabled=true;
 try{
  const response=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-Log-Name':encodeURIComponent(file.name)},body:file});
  const result=await response.json();if(!response.ok)throw new Error(result.error||`HTTP ${response.status}`);
  render(result);$('error').hidden=true;switchView('overview');
  status.textContent=`分析完成：${number(result.meta.valid_lines)} 条有效记录，${number(result.meta.invalid_lines)} 条异常记录。`;
 }catch(err){status.className='import-status failure';status.textContent=`分析失败：${err.message}`;}
 finally{button.disabled=false;}
});
