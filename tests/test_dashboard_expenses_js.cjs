const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const app=fs.readFileSync(path.join(__dirname,'../frontend/app.js'),'utf8');
const source=app.slice(app.indexOf('let dashboardMonthKey,'),app.indexOf('function selectDashboardMonth'));
class FixedDate extends Date{
 constructor(...args){super(...(args.length?args:['2026-12-30T12:00:00']));}
}
const usd=v=>v.toLocaleString('en-US',{style:'currency',currency:'USD'});
const state=process.argv.includes('--api-state')?JSON.parse(fs.readFileSync(0,'utf8')):null;
const db=state?.data||{
 invoices:[{schema:2,payments:[{date:'2026-12-29',amount:5550},{date:'2026-12-30',amount:100,voidedAt:'voided'}]}],
 estimates:[{materials:999}],
 clients:[{expenses:[
  {date:'2026-12-30',amount:'450',category:'materials',projectId:'p'},
  {date:'2026-11-20',amount:'50',category:'transport'},
  {date:'2026-06-30',amount:'10'},{date:'2026-12-31',amount:'20'},
  {date:'2026-12-32',amount:'30'},{amount:'40'}
 ]}]
};
let fails=false, apiState={revision:state?.revision||7,data:db};
const ctx=vm.createContext({db:{clients:[],invoices:[]},revision:0,lang:'en',Date:FixedDate,
 today:()=> '2026-12-30',cents:v=>Math.round(Number(v)*100),dollars:v=>v/100,esc:String,usd,t:v=>v,
 paymentList:d=>d.payments||[],api:method=>{assert.equal(method,'GET');if(fails)throw Error('offline');return apiState;}});
vm.runInContext(source,ctx);
ctx.refreshDashboardData();
assert.equal(ctx.db,db);assert.equal(ctx.revision,apiState.revision);
const html=ctx.dashboardCashChart();
assert.match(html,/data-month="2026-12"[\s\S]*?data-received="\$5,550.00" data-spent="\$450.00"[\s\S]*?data-net="\$5,100.00"/);
if(!state){
 assert.match(html,/data-month="2026-11"[\s\S]*?data-spent="\$50.00"/);
 assert.match(html,/Expenses outside the displayed period: <b>\$10.00/);
 assert.match(html,/Expenses dated after today: <b>\$20.00/);
 assert.match(html,/Expenses without a valid date: <b>\$70.00/);
 fails=true;ctx.refreshDashboardData();assert.equal(ctx.db,db);
 assert.match(ctx.dashboardCashChart(),/Displayed amounts may be outdated/);
 fails=false;ctx.refreshDashboardData();assert.doesNotMatch(ctx.dashboardCashChart(),/Displayed amounts may be outdated/);
 db.businessExpenses=[{date:'2026-12-10',amountCents:5015},{date:'2026-12-31',amountCents:100}];
 const cash=ctx.dashboardCashChart();
 assert.match(cash,/data-month="2026-12"[\s\S]*?data-spent="\$450.00"[\s\S]*?data-business="\$50.15" data-net="\$5,049.85"/);
 assert.match(cash,/Expenses dated after today: <b>\$21.00/);
 const clientCard=app.slice(app.indexOf('function clientCard()'),app.indexOf('function editCardInfo()'));
 assert.doesNotMatch(clientCard,/All active quotes|Estimated material costs/);
 assert.match(clientCard,/Actual expenses/);
}
console.log('Dashboard cash chart: saved $450 expense, $5,550 receipts, $5,100 difference verified');
