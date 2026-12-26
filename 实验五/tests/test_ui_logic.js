// Verify dashboard data binding, controls and import behavior in an isolated DOM.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
class Element {
  constructor(tag='div') { this.tag=tag;this.children=[];this.attrs={};this.style={};this.events={};this.dataset={};this.textContent='';this.value='';this.hidden=false;this.disabled=false;this.clicks=0;this.classList={toggle:(name,on)=>{this.className=on?name:'';}}; }
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=[...items];}
  setAttribute(k,v){this.attrs[k]=String(v);}
  addEventListener(k,fn){this.events[k]=fn;}
  click(){this.clicks++;if(this.events.click)this.events.click();}
}
const elements={};
const views=['overview','requests','rules','details'].map(id=>{let el=new Element();el.id=id;return el});
const nav=views.map(v=>{let el=new Element('button');el.dataset.view=v.id;return el});
const sort=['support','confidence','lift'].map(v=>{let el=new Element('button');el.dataset.sort=v;return el});
const document={
 getElementById:(id)=>elements[id]||(elements[id]=new Element()),
 createElement:(tag)=>new Element(tag),createElementNS:(_,tag)=>new Element(tag),
 querySelectorAll:(q)=>q==='.view'?views:q==='.nav-item'?nav:q==='[data-sort]'?sort:[]
};
const summary=JSON.parse(fs.readFileSync('web/data/summary.json','utf8'));
let posts=0;
const ctx={document,Intl,console,fetch:(url,options)=>{if(url==='/api/analyze'){posts++;assert.strictEqual(options.method,'POST');assert.strictEqual(options.headers['X-Log-Name'],'custom.log');}return Promise.resolve({ok:true,json:()=>Promise.resolve(summary)});},location:{hash:''},history:{replaceState:()=>{}},window:{scrollTo:()=>{}},Set,Math,encodeURIComponent};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('web/app.js','utf8'),ctx);
setTimeout(async()=>{
 assert.strictEqual(elements.pv.textContent,'42,287');
 assert.strictEqual(elements['error-rate'].textContent,'2.70%');
 assert.strictEqual(elements['rule-rows'].children.length,26);
 assert.strictEqual(elements['daily-chart'].children[0].tag,'svg');
 assert.strictEqual(elements['hour-chart'].children[0].tag,'svg');
 nav[1].events.click();assert.strictEqual(elements['page-title'].textContent,'访问明细');
 assert.strictEqual(elements['request-rows'].children.length,200);
 elements['request-search'].value='no-such-ip-or-path';elements['request-search'].events.input();
 assert.strictEqual(elements['request-rows'].children.length,0);assert.strictEqual(elements['no-requests'].hidden,false);
 elements['request-search'].value='';elements['request-search'].events.input();
 nav[2].events.click();assert.strictEqual(elements['page-title'].textContent,'页面关联推荐');
 elements['source-select'].value='/product/phone';elements['source-select'].events.change();
 const filtered=elements['rule-rows'].children;
 assert(filtered.length>0 && filtered.length<26);
 assert(filtered.every(row=>row.children[0].textContent==='/product/phone'));
 sort[1].events.click();
 elements['import-button'].click();assert.strictEqual(elements['log-file'].clicks,1);
 await elements['log-file'].events.change({target:{files:[{name:'custom.log',size:100}],value:'custom.log'}});
 assert.strictEqual(posts,1);assert.match(elements['import-status'].textContent,/分析完成/);
 assert.strictEqual(elements['import-button'].disabled,false);
 await elements['log-file'].events.change({target:{files:[{name:'large.log',size:101*1024*1024}],value:'large.log'}});
 assert.strictEqual(posts,1);assert.match(elements['import-status'].textContent,/100 MB/);
 console.log(`前端测试通过：图表与 ${summary.association.rules.length} 条规则已绑定；筛选、排序与日志导入正常。`);
},0);
