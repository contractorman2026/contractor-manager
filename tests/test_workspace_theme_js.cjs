const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const {stripTypeScriptTypes} = require('node:module');
const front = path.join(__dirname,'../frontend');

class MockElement {
  constructor() {
    this.children=[]; this.dataset={}; this.attributes={}; this.events={};
    this.classList={add(){},contains(){return false}};
    this.span={textContent:''};
  }
  append(...children){this.children.push(...children);}
  insertBefore(child,before){const i=this.children.indexOf(before);if(i<0)this.children.push(child);else this.children.splice(i,0,child);}
  before(){}
  setAttribute(name,value){this.attributes[name]=value;}
  removeAttribute(name){delete this.attributes[name];}
  addEventListener(name,fn){this.events[name]=fn;}
  querySelector(name){return name==='span'?this.span:this.children.find(c=>'#'+c.id===name)||null;}
  click(){this.events.click();}
}

function launch(code,{saved='system',dark=true,owner=true,lang='en'}={}) {
  const root=new MockElement();root.lang=lang;
  const aside=new MockElement(), nav=new MockElement(), preferences=new MockElement(), body=new MockElement();
  const select=new MockElement();select.id='workspaceLanguage';preferences.append(select);
  const companySwitch=new MockElement();companySwitch.id='companyQuickSwitch';preferences.append(companySwitch);
  const created=[], observers=[];
  const store=new Map([['cm-workspace-theme-v1',saved]]);
  const document={
    documentElement:root,readyState:'complete',body,
    createElement(){const e=new MockElement();created.push(e);return e;},
    querySelector(s){return owner?{'aside':aside,'nav':nav,'.workspace-preferences':preferences}[s]||null:null;}
  };
  vm.runInNewContext(code,{
    document,localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},
    matchMedia:()=>({matches:dark,addEventListener(){}}),
    MutationObserver:class{constructor(fn){this.fn=fn;}observe(target,opts){if(target===root&&opts.attributeFilter?.includes('lang'))observers.push(this.fn);}},
    window:{scrollTo(){}}
  });
  return {root,store,toggle:created.find(x=>x.id==='workspace-theme'),preferences,body,created,observers};
}

const versions=[fs.readFileSync(path.join(front,'workspace.js'),'utf8')];
if(typeof stripTypeScriptTypes==='function') versions.push(stripTypeScriptTypes(fs.readFileSync(path.join(front,'workspace.ts'),'utf8')));
for (const code of versions) {
  const {root,store,toggle,preferences,created,observers}=launch(code);
  assert.equal(root.dataset.theme,'dark');
  assert.equal(store.get('cm-workspace-theme-v1'),'dark');
  assert.equal(toggle.attributes.role,'switch');
  assert.equal(toggle.attributes['aria-checked'],'true');
  assert.equal(preferences.children[0].id,'workspaceLanguage');
  assert.equal(preferences.children[1],toggle);
  assert.equal(preferences.children[2].id,'companyQuickSwitch');
  assert.equal(created.filter(x=>x.id==='workspace-theme').length,1);
  assert.match(toggle.innerHTML,/theme-sun/);
  assert.match(toggle.innerHTML,/theme-moon/);
  toggle.click();
  assert.equal(root.dataset.theme,'light');
  assert.equal(toggle.attributes['aria-checked'],'false');
  assert.equal(store.get('cm-workspace-theme-v1'),'light');
  toggle.click();
  assert.equal(root.dataset.theme,'dark');
  root.lang='ru';observers.forEach(fn=>fn());
  assert.equal(toggle.attributes['aria-label'],'Тёмная тема');
  root.lang='es';observers.forEach(fn=>fn());
  assert.equal(toggle.attributes['aria-label'],'Modo oscuro');
  const persisted=launch(code,{saved:'light',dark:true,owner:false});
  assert.equal(persisted.root.dataset.theme,'light');
  assert.ok(persisted.body.children.some(x=>x.children.includes(persisted.toggle)));
  assert.equal(launch(code,{saved:'system',dark:false}).root.dataset.theme,'light');
}
console.log('Workspace day/night toggle, migration, persistence, languages and placement PASS');
