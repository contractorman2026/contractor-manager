const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const app=fs.readFileSync(require('node:path').join(__dirname,'../frontend/app.js'),'utf8');
let dialog, calls=[], alerts=[], render=0;
const p={id:'p',clientId:'c'};
const db={
 estimates:[{id:'e',clientId:'c',project:'Bath',status:'Accepted'},{id:'other',clientId:'other'},{id:'assigned',clientId:'c',projectId:'q'}],
 invoices:[{id:'i',number:'INV-1',estimateId:'e',status:'Sent'},{id:'paid',clientId:'c',status:'Paid'},{id:'assignedInvoice',estimateId:'assigned'},{id:'foreign',clientId:'other'}],
 contracts:[],archivedInvoices:[]
};
const field={value:'',reportValidity(){this.checked=true}},note={textContent:''};
const ctx=vm.createContext({db,lang:'en',activeProject:'p',revision:7,projectTab:'Project details',
 projects:()=>[p],contracts:()=>db.contracts,belongs:(d,c)=>(d.clientId||db.estimates.find(e=>e.id===d.estimateId)?.clientId)===c,
 t:x=>x,esc:x=>String(x),sum:()=>100,invoiceAmount:()=>5000,dollars:x=>x/100,usd:x=>'$'+x,invStatus:d=>d.status,
 $:id=>id==='existingProjectDocument'?field:note,foxDialog:(...args)=>{dialog=args},alert:x=>alerts.push(x),
 writeResource:(...args)=>{calls.push(args);return true},projectCard:()=>render++});
vm.runInContext(app.slice(app.indexOf('function projectOf('),app.indexOf('function projectDocs(')),ctx);
vm.runInContext(app.slice(app.indexOf('const projectLinkCopy='),app.indexOf('function projectCreateEstimate(')),ctx);
assert.deepEqual(Array.from(ctx.unassignedProjectDocuments(p,'estimate'),x=>x.id),['e']);
assert.deepEqual(Array.from(ctx.unassignedProjectDocuments(p,'invoice'),x=>x.id),['i','paid']);
ctx.projectAttachExisting('invoice');
assert.match(dialog[1],/INV-1/);
assert.doesNotMatch(dialog[1],/assignedInvoice|foreign/);
assert.equal(dialog[3](),false);
assert.equal(field.checked,true);
field.value='i';ctx.projectAttachNote('invoice');assert.match(note.textContent,/assigned together/);
db.invoices.push({id:'conflict',estimateId:'e',projectId:'q'});
assert.equal(dialog[3](),false);assert.equal(calls.length,0);assert.equal(alerts.length,1);
db.invoices.pop();
assert.equal(dialog[3](),true);
assert.equal(calls[0][1],'projects/p/assignments/invoice/i');
assert.equal(calls[0][2].projectId,'p');assert.equal(calls[0][3],7);
assert.equal(ctx.projectTab,'Invoices');assert.equal(render,1);
for(const lang of ['ru','es']){ctx.lang=lang;assert.notEqual(ctx.projectLinkText('invoice'),'Add existing invoice');}
assert.match(app,/projectAttachExisting\('estimate'\)/);
assert.match(app,/projectAttachExisting\('invoice'\)/);
console.log('Project attachment checks passed');
