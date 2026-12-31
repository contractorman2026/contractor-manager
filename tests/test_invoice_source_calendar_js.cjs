const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const read=file=>fs.readFileSync(path.join(__dirname,'../frontend',file),'utf8');
const app=read('app.js'),co=read('change-orders.js'),calendar=read('calendar.js');
const c={id:'c',name:'Client',language:'en'},other={id:'other',name:'Other'};
const order=(id,status='Approved',amountCents=20000)=>({id,number:id,description:id,status,amountCents});
const p={id:'p',name:'Bath',clientId:'c',status:'In Progress',changeOrders:[order('approved'),order('draft','Draft'),order('fully')]};
const q={id:'q',name:'Roof',clientId:'c',status:'Completed',changeOrders:[order('complete')]};
const r={id:'r',clientId:'other',changeOrders:[order('foreign')]};
const e={id:'e',clientId:'c',client:'Client',project:'Bath',projectId:'p'};
const db={clients:[c,other],projects:[p,q,r],estimates:[e],invoices:[{id:'i',changeOrderId:'approved',amount:50},{id:'f',changeOrderId:'fully',amount:200}]};
let rendered=0,alerts=0;
const ctx=vm.createContext({db,activeClient:'c',activeProject:null,lang:'en',dict:{},spanish:{},editingInvoiceBase:null,invoiceDraft:null,
 projects:()=>db.projects,projectOwner:p=>db.clients.find(c=>c.id===p.clientId),clientFor:d=>db.clients.find(c=>c.id===d.clientId),
 belongs:(d,id)=>d.clientId===id,company:()=>({documentLanguage:'en'}),today:()=> '2026-12-30',
 crypto:{randomUUID:()=> 'new'},invoiceAmount:d=>Math.round(d.amount*100),dollars:c=>c/100,usd:x=>'$'+x,
 nextInvoiceNumber:()=> 'INV-9',projectStats:()=>({available:100000}),estimatePreviewTotals:()=>({depositCents:30000}),
 t:x=>x,esc:x=>String(x??''),go:()=>rendered++,invoiceEditor:()=>rendered++,alert:()=>alerts++});
vm.runInContext(co.slice(0,co.indexOf('function canDeleteChange')),ctx);
vm.runInContext(app.slice(app.indexOf('function invoiceEstimateAllowed'),app.indexOf('function invoiceEditorDraft')),ctx);
ctx.newInvoice();
let html=ctx.invoiceSourceSelect(ctx.invoiceDraft,null,false);
assert.match(html,/estimate:e/);assert.match(html,/change:approved/);assert.match(html,/\$150/);assert.match(html,/change:complete/);
assert.doesNotMatch(html,/change:(draft|fully|foreign)/);
assert.equal(ctx.selectInvoiceSource('change:approved'),true);
assert.equal(ctx.invoiceDraft.amount,150);assert.equal(ctx.invoiceDraft.projectId,'p');assert.equal(ctx.invoiceDraft.clientId,'c');
assert.equal(ctx.invoiceDraft.estimateId,'');assert.equal(ctx.invoiceDraft.status,'');assert.equal(ctx.invoiceDraft.changeOrderId,'approved');
ctx.setPaymentType('Full Payment',false);assert.equal(ctx.invoiceDraft.amount,150);assert.match(ctx.invoiceDraft.description,/approved/);
assert.equal(ctx.selectInvoiceSource('change:foreign'),false);assert.equal(ctx.selectInvoiceSource('change:draft'),false);assert.equal(alerts,2);
ctx.selectInvoiceSource('estimate:e');assert.equal(ctx.invoiceDraft.changeOrderId,'');assert.equal(ctx.invoiceDraft.amount,300);
ctx.selectInvoiceSource('change:approved');ctx.selectInvoiceSource('');assert.equal(ctx.invoiceDraft.changeOrderId,'');assert.equal(ctx.invoiceDraft.projectId,'');assert.equal(ctx.invoiceDraft.amount,0);
ctx.activeProject='p';ctx.newInvoice('', 'approved');assert.equal(ctx.invoiceDraft.changeOrderId,'approved');
assert.doesNotMatch(ctx.invoiceSourceSelect(ctx.invoiceDraft,p,false),/change:complete/);
// A paid / fully reserved existing linked invoice is still visible and locked.
const existing={...ctx.invoiceDraft,id:'f',changeOrderId:'fully'};
assert.match(ctx.invoiceSourceSelect(existing,p,true),/change:fully" selected/);
assert.match(ctx.invoiceSourceSelect(existing,p,true),/disabled/);
assert.equal(ctx.invoiceDraft.status,'');
assert.ok(app.includes("'/projects/'+encodeURIComponent(d.projectId)+'/change-orders/'+encodeURIComponent(d.changeOrderId)"));
// Calendar preserves history and hides completed projects from default views/new appointment options.
const event=(id,start)=>({id,start,end:start+60,title:id});
p.calendarEvents=[event('active',1)];q.calendarEvents=[event('complete',2)];r.calendarEvents=[event('other',4)];
db.calendarEvents=[event('unassigned',3)];
Object.assign(ctx,{revision:1,page:'Calendar',renderCalendar:()=>{},$:()=>({focus(){},parentElement:{prepend(){}}}),
 foxDialog:(title,body)=>{ctx.dialog=body},calendarRow:(p,e)=>e.id,document:{createElement:()=>({setAttribute(){}})},
 deleteControlContent:()=>'',calendarFocus:new Date('2026-12-30T12:00:00')});
const source=(file,name)=>{const start=file.indexOf('function '+name+'(');const end=file.indexOf('\nfunction ',start+1);return file.slice(start,end)};
vm.runInContext("let onlyUnassigned=false, completedAppointments=false; const appointmentVersions=new WeakMap();\n"+
 ['calendarProjectActive','calendarDate','derivedProjectEvents','projectCalendar','appointmentForm','calendarRows','setCalendarFilter'].map(n=>source(calendar,n)).join('\n'),ctx);
const ids=()=>Array.from(ctx.calendarRows(),r=>r.e.id);
assert.deepEqual(ids(),['active','unassigned','other']);
ctx.setCalendarFilter('completed');assert.deepEqual(ids(),['complete']);
ctx.setCalendarFilter('unassigned');assert.deepEqual(ids(),['unassigned']);
ctx.setCalendarFilter('all');q.status='In Progress';assert.deepEqual(ids(),['active','complete','unassigned','other']);q.status='Completed';
ctx.appointmentForm();assert.match(ctx.dialog,/value="p"/);assert.doesNotMatch(ctx.dialog,/value="q"/);
ctx.dialog='';ctx.appointmentForm('q');assert.equal(ctx.dialog,'');
ctx.appointmentForm('q','complete');assert.match(ctx.dialog,/value="q" selected/);
assert.doesNotMatch(ctx.projectCalendar(q),/New appointment/);assert.match(ctx.projectCalendar(q),/complete/);
assert.equal(q.calendarEvents.length,1);
p.start='2026-12-30';p.end='2027-01-03';
p.tasks=[{id:'task',name:'Paint',status:'To Do',end:'2027-01-01'},{id:'cancel',name:'Cancel',status:'Cancelled',end:'2027-01-02'}];
assert.deepEqual(Array.from(ctx.derivedProjectEvents(p),e=>e.id),['start','end','task']);
assert.ok(ids().includes('task'));assert.ok(!ids().includes('cancel'));
console.log('Invoice source and completed calendar project checks passed');
