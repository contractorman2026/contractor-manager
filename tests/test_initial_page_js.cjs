const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const app=fs.readFileSync(path.join(__dirname,'../frontend/app.js'),'utf8');
const initial=app.match(/\blet page='[^']+',draft=null;/)?.[0];
assert.ok(initial);
const start=app.indexOf('function go(p)');
const end=app.indexOf('function addDemoClients()',start);
assert.ok(start>=0&&end>start);
const navigation=app.slice(start,end);
const boot=app.match(/initCalendar\(\);\s*initChangeOrders\(\);\s*render\(\);\s*$/)?.[0];
assert.ok(boot);
function open(){
  const elements={workspaceLanguage:{setAttribute(){},previousElementSibling:{}},nav:{},app:{}};
  const ctx=vm.createContext({
    $:id=>elements[id],document:{documentElement:{}},lang:'en',
    t:v=>v,refreshCompanySwitcher(){},updateBrand(){},
    db:{clients:[],estimates:[],invoices:[]},usd:v=>String(v),sum:()=>0,
    refreshDashboardData(){},statusAttentionSummary:()=>'',dashboardCashChart:()=>'<div>Cash summary</div>',esc:v=>v,
    clientSearch:'',clientCountText:()=>'',clientRows:()=>'',
    initCalendar(){},initChangeOrders(){},activeClient:null,activeProject:null
  });
  vm.runInContext(initial+navigation+boot,ctx);
  assert.match(elements.app.innerHTML,/<h1>Business overview<\/h1>/);
  assert.match(elements.nav.innerHTML,/data-workspace-page="Dashboard" class="active"/);
  return {ctx,elements};
}
const {ctx,elements}=open();
ctx.go('Clients');
assert.match(elements.app.innerHTML,/<h1>Clients<\/h1>/);
assert.match(elements.nav.innerHTML,/data-workspace-page="Clients" class="active"/);
ctx.go('Dashboard');
assert.match(elements.app.innerHTML,/<h1>Business overview<\/h1>/);
// A fresh page context always starts on Dashboard regardless of the previous view.
ctx.go('Clients');
open();
console.log('Dashboard initial render, fresh page and ordinary navigation PASS');
