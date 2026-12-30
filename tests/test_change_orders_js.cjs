const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const front = path.join(__dirname, '../frontend');
const app = fs.readFileSync(path.join(front, 'app.js'), 'utf8');

function source(name) {
  const start = app.indexOf('function ' + name + '(');
  assert.notEqual(start, -1);
  return app.slice(start, app.indexOf('\nfunction ', start + 1));
}

const db = {invoices: []};
const project = {id:'p', changeOrders:[{id:'a', amountCents:200000, status:'Draft'}]};
const docs = {
  es:[{id:'e', status:'Accepted', total:9500}], ins:db.invoices,
  cs:[{estimateId:'e', status:'Signed', amount:10000}], xs:[{amount:123.45}]
};
const context = vm.createContext({
  db, project, projects:()=>[project], projectDocs:()=>docs,
  cents:x=>Math.round(Number(x)*100), dollars:x=>x/100, sum:x=>x.total, estimatePreviewTotals:x=>({totalCents:Math.round(x.total*100)})
});
const functions = ['invoiceAmount', 'paymentList', 'received', 'projectNumbers'].map(source);
vm.runInContext(fs.readFileSync(path.join(front, 'change-orders.js'), 'utf8')+'\n'+functions.join('\n'), context);
const totals = () => context.projectNumbers(project);

assert.equal(totals().budget, 1000000);
project.changeOrders[0].status='Approved';
assert.equal(totals().budget, 1200000);
assert.equal(context.changeOrderAvailable('a'), 200000);
assert.equal(context.canDeleteChange(project.changeOrders[0]),true);
assert.equal(context.canReopenChange(project.changeOrders[0]),true);
for (const status of ['Draft','Sent','Declined']) {
  assert.equal(context.canDeleteChange({id:'a',status}),true);
  assert.equal(context.canReopenChange({id:'a',status}),false);
}
db.archivedInvoices=[{changeOrderId:'a'}];
assert.equal(context.canDeleteChange(project.changeOrders[0]),false);
assert.equal(context.canReopenChange(project.changeOrders[0]),false);
db.archivedInvoices=[];

db.invoices.push({schema:2, id:'i', changeOrderId:'a', status:'Sent', amount:1200, payments:[{amount:500}]});
assert.equal(context.changeOrderAvailable('a'), 80000);
assert.equal(context.canDeleteChange(project.changeOrders[0]),false);
assert.equal(context.changeOrderAvailable('a','i'), 200000);
assert.equal(totals().remaining, 1150000);

db.invoices.push(
  {schema:2, status:'Sent', amount:5800, payments:[{amount:3500},{amount:1000}]},
  {schema:2, status:'Draft', amount:999, payments:[]}
);
assert.deepEqual([totals().remaining, totals().unpaid, totals().unbilled], [700000,200000,500000]);
assert.equal(totals().cost, 12345);
db.invoices.push({status:'Paid',total:200.35}, {status:'Unpaid',total:50.75});
assert.deepEqual([totals().remaining,totals().unpaid,totals().unbilled], [679965,205075,474890]);
db.invoices.push({schema:2,status:'Sent',amount:7500,payments:[{amount:7500}]});
assert.deepEqual([totals().remaining,totals().unpaid,totals().unbilled], [0,205075,0]);
console.log('Change order and project balance tests PASS');

// A document linked through an estimate must display the same contracted amount
// as the project card, while the estimate's billing limit remains independent.
Object.assign(project,{clientId:'client'});
Object.assign(docs.es[0],{clientId:'client',projectId:'p'});
db.estimates=docs.es;
db.invoices.splice(0,db.invoices.length,
  {schema:2,id:'work',clientId:'client',estimateId:'e',amount:5000,payments:[{amount:5000}]},
  {schema:2,id:'extra',clientId:'client',projectId:'p',changeOrderId:'a',amount:2000,payments:[]}
);
Object.assign(context,{
  belongs:(invoice,clientId)=>invoice.clientId===clientId,
  dt:(_,key)=>key,usd:amount=>amount.toFixed(2)
});
vm.runInContext(['projectOf','projectStats','invoiceSummary','invoicePDFData'].map(source).join('\n'),context);
for(const invoice of db.invoices){
  const summary=context.invoiceSummary(invoice);
  assert.equal(summary.total,1200000);
  assert.equal(summary.paid,500000);
  assert.equal(summary.previousPaid,invoice.id==='work'?0:500000);
  assert.match(context.invoicePDFData(invoice).notes,/Project total: 12000\.00/);
}
assert.equal(context.projectStats('e').available,450000);
docs.es[0].projectId='';
assert.match(context.invoicePDFData(db.invoices[0]).notes,/Estimate total: 9500\.00/);
assert.equal(context.invoiceSummary({id:'standalone',clientId:'client'}),null);
console.log('Invoice project summary tests PASS');

// An estimate without a project can be billed from a project card.
db.invoices[0].projectId=project.id;
Object.assign(context,{
  contracts:()=>[],projectOwner:()=>({expenses:[]})
});
vm.runInContext(source('projectDocs'),context);
assert.deepEqual(Array.from(context.projectDocs(project).ins,i=>i.id),['work','extra']);
const selected=context.projectNumbers(project);
assert.equal(selected.paid,500000);
assert.equal(selected.unpaid,200000);
assert.match(context.invoicePDFData(db.invoices[0]).notes,/Project total: 2000.00/);

// Preview and export use the same server revision and the saved payment history.
context.revision=1;
context.loadProjectFinancials=()=>{
  context.revision=2;
  return {budgetCents:110001,receivedCents:500020};
};
vm.runInContext(source('previewInvoiceSummary'),context);
const staleCopy={...db.invoices[0],payments:[]};
assert.equal(context.previewInvoiceSummary(staleCopy,true),null);
const confirmed=context.previewInvoiceSummary(staleCopy,false);
assert.equal(confirmed.invoice,db.invoices[0]);
assert.equal(confirmed.summary.total,110001);
assert.equal(confirmed.summary.previousPaid,20);

const savedInvoice={id:'saved',schema:2,status:'Draft',description:'Before',amount:'50.00',payments:[]};
const withPayment={...savedInvoice,status:'Sent',payments:[{amount:'20.00'}]};
Object.assign(context,{editingInvoiceBase:savedInvoice,invoiceDraft:{...savedInvoice,description:'My draft'},
  structuredClone,$:()=>null,refreshInvoiceTotals:()=>{}});
vm.runInContext(source('reconcileInvoiceEditor'),context);
const savedState={data:{invoices:[withPayment]},revision:2};
assert.equal(context.reconcileInvoiceEditor(savedState),true);
assert.equal(context.invoiceDraft.description,'My draft');
assert.deepEqual(context.invoiceDraft.payments,withPayment.payments);
assert.equal(context.invoiceDraft.status,'Sent');
assert.equal(context.reconcileInvoiceEditor({revision:3,data:{invoices:[{...withPayment,description:'Concurrent edit'}]}}),false);
assert.equal(context.reconcileInvoiceEditor({revision:3,data:{invoices:[]}}),false);

const remote={...withPayment,description:'Remote description',instructions:'Remote instructions'};
let resolve;
Object.assign(context,{lang:'en',t:key=>key,esc:value=>String(value??''),
  foxDialog:(title,body,action,callback)=>{resolve=callback},invoiceEditor:()=>{},
  $:()=>({value:'local'})});
vm.runInContext(source('reviewInvoiceChanges'),context);
context.reviewInvoiceChanges({revision:3,data:{invoices:[remote]}},remote);
assert.equal(context.invoiceDraft.description,'My draft');
resolve();
assert.equal(context.invoiceDraft.description,'My draft');
assert.equal(context.invoiceDraft.instructions,'Remote instructions');
assert.deepEqual(context.invoiceDraft.payments,withPayment.payments);
assert.equal(remote.description,'Remote description');

Object.assign(context,{nextInvoiceNumber:()=>'INV-0099',clientFor:()=>null});
vm.runInContext(source('invoiceEditorDraft'),context);
const historical={id:4,number:'INV-0004',estimateId:3,clientId:'client',projectId:'p',status:'Paid',
  total:61.75,issue:'2025-01-01',due:'2025-01-15',documentLanguage:'es',
  companySnapshot:{name:'Historical Company'},notes:'Original terms',items:[{qty:1,rate:61.75}]};
const converted=context.invoiceEditorDraft(historical);
assert.equal(converted.amount,61.75);
assert.equal(converted.payments.length,1);
assert.equal(converted.payments[0].amount,61.75);
assert.equal(converted.payments[0].method,'Legacy');
for(const field of ['id','number','estimateId','projectId','clientId','issue','due','companySnapshot','documentLanguage','items']){
  assert.deepEqual(converted[field],historical[field]);
}
assert.equal(historical.schema,undefined);

// Opening the contract from a list supplies a string even for historical numeric estimate IDs.
Object.assign(context,{contractDefaults:{},clientFor:()=>null,company:()=>({}),
 id:()=>'contract',nextContractNumber:()=>'CTR-0001',today:()=>'2026-12-10',
 enabled:(d,k)=>!d.hiddenFields?.includes(k),go:()=>{},usd:n=>'$'+n.toFixed(2),
 estimatePreviewTotals:d=>({totalCents:91,depositCents:d.hiddenFields?.includes('deposit')?0:46})});
const fractionalEstimate={id:71,client:'Synthetic',items:[{name:'Service',qty:'0.5',rate:'2.01',unit:'h'}],
 discount:'0.10',deposit:50,terms:[{text:'Synthetic terms'}]};
context.db.estimates=[fractionalEstimate];
vm.runInContext(source('newContract'),context);
context.newContract('71');
assert.deepEqual([context.contractDraft.estimateId,context.contractDraft.amount,context.contractDraft.depositAmount,
 context.contractDraft.payment],[71,0.91,0.46,'Deposit: $0.46\nSynthetic terms']);
fractionalEstimate.hiddenFields=['deposit'];
context.newContract('71');
assert.equal(context.contractDraft.depositAmount,0);
assert.equal(context.contractDraft.payment,'Synthetic terms');
