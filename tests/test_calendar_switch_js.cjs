const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const panels = [];
const nodes = {
  calendarLink: { isConnected:true, replaceChildren(){ panels.length=0; }, append(panel){ panels.push(panel); } },
  appleCalendar:{value:'a'}, googleCalendar:{value:'g'}, foxConfirm:{}
};
let active='', dialog;
const context = {
  matchMedia:()=>({addEventListener(){}}), setInterval(){}, page:'Calendar', lang:'ru',
  ownerProfile:{localCalendarAccess:true,sharedMacCalendar:true,companyId:'legacy'},
  document:{createElement:()=>({
    isConnected:true, buttons:{},
    querySelector(selector){
      if(this.innerHTML.includes(selector.slice(1)+'"'))return this.buttons[selector]??={};
    }
  })},
  $:key=>nodes[key], esc:String, alert:assert.fail,
  foxDialog(title,body,action,confirm){dialog={body,confirm};}
};
vm.createContext(context);
vm.runInContext(fs.readFileSync('frontend/calendar.js','utf8')+
  '\nfunction t(key){return calendarLabels[key]?.[0]||key;}',context);
context.calendarAPI=async(path,body)=>{
  const provider=path.startsWith('google/')?'Google':'Apple';
  if(path.endsWith('status'))return {enabled:active===provider,issues:{},connection:active===provider?'connected':'disconnected'};
  if(path.endsWith('calendars'))return [{id:'g',title:'Demo',source:'Test'}];
  if(path.endsWith('connection')){
    if(active&&body.calendar)assert.equal(body.switch,true);
    active=body.calendar?provider:'';
  }
};
context.refreshCalendar=()=>{};
(async()=>{
  await context.calendarStatus();
  assert.equal(panels.length,2);
  await panels[0].buttons['.calendar-connect'].onclick();
  await dialog.confirm();
  for(const provider of ['Apple','Google']){
    await context.calendarStatus();
    assert.deepEqual(panels.map(p=>p.id),[provider.toLowerCase()+'Connection']);
    assert.ok(!panels[0].buttons['.calendar-connect']);
    await panels[0].buttons['.calendar-switch'].onclick();
    assert.match(dialog.body,/Встречи останутся/);
    assert.equal(active,provider);
    await dialog.confirm();
    assert.notEqual(active,provider);
  }
  await context.calendarStatus();
  await panels[0].buttons['.calendar-disconnect'].onclick();
  await dialog.confirm();
  await context.calendarStatus();
  assert.equal(panels.length,2);
  console.log('Calendar switch UI logic passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
