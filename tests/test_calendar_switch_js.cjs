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
    assert.ok(!('switch' in body));
    active=body.calendar?provider:'';
  }
};
context.refreshCalendar=()=>{};
(async()=>{
  await context.calendarStatus();
  assert.equal(panels.length,2);
  for(const [index,provider] of ['Apple','Google'].entries()){
    await panels[index].buttons['.calendar-connect'].onclick();
    await dialog.confirm();
    await context.calendarStatus();
    assert.deepEqual(panels.map(p=>p.id),['appleConnection','googleConnection']);
    assert.match(panels[1-index].innerHTML,/One calendar per company|уже подключён/);
    assert.match(panels[index].innerHTML,/cal-guide/);
    assert.doesNotMatch(panels[1-index].innerHTML,/calendar-create|calendar-connect"/);
    assert.doesNotMatch(panels[index].innerHTML,/calendar-switch|calendar-connect"/);
    await panels[index].buttons['.calendar-disconnect'].onclick();
    assert.equal(active,provider);
    await dialog.confirm();
    await context.calendarStatus();
    assert.equal(panels.length,2);
  }
  context.ownerProfile.localCalendarAccess=false;
  await context.calendarStatus();
  for(const panel of panels){
    assert.match(panel.innerHTML,/Windows.*Android/);
    assert.doesNotMatch(panel.innerHTML,/calendar-create|calendar-connect"/);
  }
  console.log('Single active calendar UI logic passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
