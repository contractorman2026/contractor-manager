const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const app=fs.readFileSync(require('node:path').join(__dirname,'../frontend/app.js'),'utf8');
const c={id:'c',name:'Test',email:'test@example.test',phone:'555-0100',address:'Synthetic street',language:'es',expenses:[{amount:450}]};
const db={clients:[c],estimates:[],invoices:[]};
const nodes={app:{},clientTabBody:{},clientForm:{},clientFormError:{},foxConfirm:{},cName:{value:'Updated'},cEmail:{value:'new@example.test'},cPhone:{value:'555-0101'},cAddress:{value:'New address'},cLanguage:{value:'ru'}};
let closed=0,rendered=0,patch,goPage,form;
const ctx=vm.createContext({db,activeClient:'c',clientTab:'Expenses',activeProject:null,revision:4,
 t:s=>s,esc:v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;'),$:id=>nodes[id],
 belongs:()=>true,projects:()=>[],contracts:()=>[],changeOrders:()=>[],cents:v=>Number(v)*100,dollars:v=>v/100,usd:v=>'$'+v,
 statusAttentionSummary:()=>'',expenseFields:()=>'<input id="expenseAmount">',expenseTable:()=>'<div>expense-list</div>',
 estimateRecordTable:()=>'<div>estimate-list</div>',invoiceRecordTable:()=>'<div>invoice-list</div>',projectList:()=>'',contractsList:()=>'',
 clientLanguageSelect:(id,lang)=>`<select id="${id}">${lang}</select>`,
 foxDialog:(title,body)=>{form={title,body};return {classList:{add(){}},close(){closed++;}}},
 writeResource:(method,url,contact)=>{patch={method,url,contact};Object.assign(c,contact);return true;},
 renderClientResults:()=>rendered++,returnToClient:()=>{},go:v=>goPage=v,window:{scrollTo(){}}});
const slice=(a,b)=>app.slice(app.indexOf(a),app.indexOf(b,app.indexOf(a)+1));
vm.runInContext(slice('function clientFormDialog(','function createClient(')+slice('function clientCard()','\nObject.assign(dict,')+slice('function openClientAt(','function returnClient('),ctx);
ctx.openClientAt(0);assert.equal(ctx.clientTab,'Expenses');assert.equal(goPage,'ClientCard');
ctx.clientCard();assert.match(nodes.app.innerHTML,/client-card-contact/);assert.match(nodes.app.innerHTML,/test@example.test/);
assert.match(nodes.app.innerHTML,/editCardInfo\(\)/);assert.match(nodes.app.innerHTML,/clientTab='Expenses'/);
assert.doesNotMatch(nodes.app.innerHTML,/General information/);assert.match(nodes.clientTabBody.innerHTML,/expense-list/);
ctx.clientTab='Invoices';ctx.clientCard();assert.match(nodes.app.innerHTML,/test@example.test/);assert.match(nodes.clientTabBody.innerHTML,/invoice-list/);
ctx.editCardInfo();assert.equal(form.title,'Edit client');assert.match(form.body,/test@example.test/);assert.match(form.body,/cLanguage">es/);
nodes.clientForm.onsubmit({preventDefault(){}});
assert.equal(patch.method,'PATCH');assert.equal(patch.url,'clients/c');assert.equal(patch.contact.language,'ru');
assert.equal(closed,1);assert.equal(rendered,0);assert.equal(ctx.clientTab,'Invoices');assert.match(nodes.app.innerHTML,/new@example.test/);assert.match(nodes.clientTabBody.innerHTML,/invoice-list/);
ctx.clientFormDialog(c);nodes.clientForm.onsubmit({preventDefault(){}});assert.equal(rendered,1);
console.log('Client header, expense tab and shared edit dialog checks passed');
