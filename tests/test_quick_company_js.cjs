const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const front = path.join(__dirname,'../frontend');
const team = fs.readFileSync(path.join(front,'team.js'),'utf8');
const words = team.slice(0,team.indexOf('async function teamApi'));
const source=team.slice(team.indexOf('// Persistent workspace selector'));
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const first={id:'a',name:'First'}, second={id:'b',name:'Second & Co'};
let companies=[first], calls=[], fail=false, redirected=false, closed=false, dialogContent;
const button={}, host={hidden:true,innerHTML:'',querySelector:()=>button};
const select={value:'a'}, confirmButton={}, error={}, form={};
const ctx=vm.createContext({
  lang:'en',ownerProfile:{companyId:'a'},company:()=>first,esc,
  document:{getElementById:()=>host},
  teamApi:async (route,body)=>{
    if(route==='companies')return companies;
    calls.push({route,body});
    if(fail)throw Error('Synthetic error');
  },
  foxDialog:(title,content,action,callback,danger,opts)=>{
    dialogContent={title,content,action,opts};
    confirmButton.disabled=false;select.disabled=false;
    return {close(){closed=true;}};
  },
  $:id=>({quickCompany:select,foxConfirm:confirmButton,quickCompanyError:error,quickCompanyForm:form})[id],
  location:{replace:url=>{redirected=url;}}
});
vm.runInContext(words+source,ctx);
(async()=>{
  await ctx.refreshCompanySwitcher();
  assert.equal(host.hidden,true);
  companies=[first,second,{id:'c',name:'Third'}];
  vm.runInContext('quickCompanies=null',ctx);
  await ctx.refreshCompanySwitcher();
  assert.equal(host.hidden,false);
  assert.match(host.innerHTML,/aria-haspopup="dialog"/);
  assert.match(host.innerHTML,/Switch company/);
  ctx.lang='ru';await ctx.refreshCompanySwitcher();
  assert.match(host.innerHTML,/Сменить компанию/);
  ctx.lang='es';await ctx.refreshCompanySwitcher();
  assert.match(host.innerHTML,/Cambiar de empresa/);
  button.onclick();
  assert.match(dialogContent.content,/Second &amp; Co/);
  assert.match(dialogContent.content,/Third/);
  assert.equal(dialogContent.opts.form,'quickCompanyForm');
  const event={preventDefault(){}};
  await form.onsubmit(event);
  assert.equal(closed,true);
  assert.equal(calls.length,0);
  button.onclick();select.value='invalid';await form.onsubmit(event);
  assert.equal(calls.length,0);
  select.value='b';fail=true;await form.onsubmit(event);
  assert.equal(error.hidden,false);
  assert.equal(confirmButton.disabled,false);
  fail=false;await form.onsubmit(event);
  assert.equal(calls[1].route,'switch');
  assert.equal(calls[1].body.id,'b');
  assert.equal(redirected,'/');
  assert.equal(confirmButton.disabled,true);
  console.log('Company button visibility, selection, languages and error handling PASS');
})().catch(err=>{console.error(err);process.exitCode=1;});
