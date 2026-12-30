const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const app=fs.readFileSync(path.join(__dirname,'../frontend/app.js'),'utf8');
const change=fs.readFileSync(path.join(__dirname,'../frontend/change-orders.js'),'utf8');
const start=app.indexOf('const editableStatuses=');
const end=app.indexOf('function newEstimate()',start);
assert.ok(start>=0&&end>start);
let reports=0,requests=0;
const note={textContent:'',hidden:false};
const el={reportValidity(){reports++;return false;}};
const ctx=vm.createContext({
 lang:'en',t:s=>s,esc:v=>String(v??''),$:id=>id.endsWith('Note')?note:el,
 alert(){},invStatus:r=>r.displayStatus||r.status,
 draft:{status:''},invoiceDraft:{status:''},contractDraft:{status:''},
 XMLHttpRequest:class{constructor(){requests++;}}
});
vm.runInContext(app.slice(start,end),ctx);
for(const kind of ['estimate','invoice','contract','change','project']){
 const html=ctx.statusField(kind,'field','');
 assert.match(html,/required/);
 assert.match(html,/<option value="" disabled selected>/);
 assert.equal(ctx.requireStatus(kind,'','field'),false);
 assert.equal(ctx.requireStatus(kind,'invalid','field'),false);
}
assert.equal(reports,10);
for(const [kind,pending,done] of [
 ['estimate','Sent','Accepted'],['change','Draft','Approved'],['contract','Awaiting Signature','Signed'],
 ['invoice','Sent','Paid'],['project','Planned','Completed']
]){
 assert.notEqual(ctx.statusReminder(kind,pending),'');
 assert.equal(ctx.statusReminder(kind,done),'');
 ctx.updateStatusReminder(kind,'field',pending);
 assert.equal(note.hidden,false);
 ctx.updateStatusReminder(kind,'field',done);
 assert.equal(note.hidden,true);
}
assert.match(ctx.statusReminder('invoice','Draft'),/excluded/);
assert.match(ctx.statusReminder('invoice','Sent'),/included/);
assert.match(ctx.statusReminder('project','Planned'),/does not change/);
assert.match(ctx.statusField('invoice','invoiceEditorStatus','Sent','','Paid'),/aria-live="polite" hidden/);
assert.match(ctx.statusField('estimate','estimateStatus','Accepted'),/<option value="Accepted" selected>/);
for(const lang of ['ru','es']){
 ctx.lang=lang;
 assert.ok(ctx.statusReminder('estimate','Draft').length>20);
 assert.notEqual(ctx.statusReminder('estimate','Draft'),'Not counted as an accepted estimate in the project budget. Review the status after the customer decides.');
}
ctx.lang='en';
const scoped={
 estimates:[{status:'Draft'},{status:'Accepted'},{status:'Sent'}],
 invoices:[{status:'Draft'},{status:'Sent',displayStatus:'Paid'}],
 contracts:[{status:'Signed'}],changes:[{status:'Sent'},{status:'Approved'}],projects:[{status:'Completed'}]
};
const summary=ctx.statusAttentionSummary(scoped);
assert.match(summary,/Estimates: <b>2<\/b>/);
assert.match(summary,/Invoices: <b>1<\/b>/);
assert.match(summary,/Change Orders: <b>1<\/b>/);
assert.doesNotMatch(summary,/Contracts:|Projects: <b>/);
assert.equal(ctx.statusAttentionSummary({estimates:[{status:'Accepted'}]}),'');
function functionSource(name){
 const a=app.indexOf('function '+name+'('),b=app.indexOf('\nfunction ',a+1);
 return app.slice(a,b);
}
// Saving with an empty selection must not attempt a request or mutate any document.
vm.runInContext(functionSource('storeEstimate').split('\nconst estimateQuotes')[0]+'\n'+functionSource('validateInvoice')+'\n'+functionSource('storeContract'),ctx);
ctx.invoiceAmount=()=>0;
assert.equal(ctx.storeEstimate(),false);
assert.equal(ctx.validateInvoice(),false);
assert.equal(ctx.storeContract(),false);
assert.equal(requests,0);
assert.match(app,/notes:'',status:''\};if\(activeClient\)/);
assert.match(app,/due:today\(\),status:'',instructions:/);
assert.match(app,/start:'',end:'',status:'',\s*scope:/);
assert.match(app,/status:'',start:'',end:'',notes:''\};foxDialog/);
assert.match(change,/statusField\('change','coStatus',o.status\)/);
console.log('Explicit status selection, persistent localized reminders and distinction between billed and unapproved PASS');
