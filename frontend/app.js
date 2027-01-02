
const dict={"Dashboard": "Главная", "Clients": "Клиенты", "Estimates": "Сметы", "Price Book": "Расценки", "Invoices": "Счета", "Business overview": "Обзор бизнеса", "+ New estimate": "+ Новая смета", "Your private local workspace": "Ваше локальное рабочее пространство", "Quoted value": "Сумма предложений", "Local data & backup": "Данные и резервные копии", "Data is stored in SQLite on this Mac. Export a backup regularly.": "Данные хранятся в SQLite на этом Mac. Регулярно скачивайте резервные копии.", "Export backup": "Скачать резервную копию", "Restore backup": "Восстановить копию", "Name": "Имя", "Email": "Эл. почта", "Phone": "Телефон", "Address": "Адрес", "+ Add client": "+ Добавить клиента", "Starter rates are examples — adjust to your actual pricing.": "Начальные расценки приведены для примера — укажите свои цены.", "Service": "Услуга", "Unit": "Ед. изм.", "Rate ($)": "Цена ($)", "+ Add service": "+ Добавить работу", "Project": "Проект", "Client": "Клиент", "Status": "Статус", "Total": "Итого", "Open": "Открыть", "Create an invoice from a saved estimate.": "Создайте счёт из сохранённой сметы.", "Amount": "Сумма", "Unpaid": "Не оплачен", "Paid": "Оплачен", "View": "Просмотр", "Estimate builder": "Создание сметы", "Back": "Назад", "Customer & project": "Клиент и проект", "Choose existing client": "Выберите клиента из базы", "Select client": "Выбрать клиента", "Client name": "Имя клиента", "Property address": "Адрес объекта", "Project name": "Название проекта", "Scope of work": "Перечень работ", "Description": "Описание", "Qty": "Кол-во", "Rate": "Цена", "Custom": "Своя работа", "Pricing & terms": "Стоимость и условия", "Material cost ($)": "Себестоимость материалов ($)", "Material markup (%)": "Наценка на материалы (%)", "Discount ($)": "Скидка ($)", "Deposit (%)": "Предоплата (%)", "Notes / scope exclusions": "Примечания / исключения из объёма работ", "Draft": "Черновик", "Sent": "Отправлена", "Accepted": "Принята", "Declined": "Отклонена", "Save estimate": "Сохранить смету", "Preview / PDF": "Просмотр / PDF", "Create invoice": "Создать счёт", "Print / Save as PDF": "Печать / Сохранить PDF", "Deposit: ": "Предоплата: ", "Enter a name": "Введите имя", "Enter client and project": "Укажите клиента и проект", "Browser storage unavailable. Export a backup before closing.": "Хранилище браузера недоступно. Скачайте резервную копию перед закрытием.", "Replace current local records with backup?": "Заменить текущие данные резервной копией?", "Invalid backup file": "Некорректный файл резервной копии", "LVP Flooring Installation": "Монтаж LVP", "Carpet Removal": "Демонтаж ковролина", "Interior Painting": "Внутренняя покраска", "Drywall Installation": "Монтаж гипсокартона", "Subfloor Replacement": "Замена чернового пола", "New service": "Новая услуга", "Custom work": "Индивидуальная работа"};Object.assign(dict,{"Edit":"Редактировать","Save changes":"Сохранить изменения","Cancel":"Отмена","Edit client":"Редактирование клиента","Add client":"Добавление клиента"});Object.assign(dict,{"Search clients":"Поиск клиентов","Search by name, phone, email or address":"Поиск по имени, телефону, email или адресу","Clear":"Очистить","No clients found":"Клиенты не найдены","Showing":"Показано","of":"из"});Object.assign(dict,{"Add 10 demo clients":"Добавить 10 тестовых клиентов","Remove demo clients":"Удалить тестовых клиентов","Remove only demo clients?":"Удалить только тестовых клиентов?","Demo":"Тест"});let clientSearch="";let lang=ownerProfile.language||"en";;function t(v){return lang==="ru"?(dict[v]||v):lang==="es"?(spanish[v]||v):v}function setLang(v){authRequest("language",{language:v});lang=v;try{localStorage.setItem("foxfix-lang",v)}catch{};render()}
const key='foxfix-local-v1'; const demoClients=[{"id": "demo-client-1", "name": "James Miller", "email": "james.miller@example.com", "phone": "(717) 555-0110", "address": "100 Example Lane, Carlisle, PA", "demo": true}, {"id": "demo-client-2", "name": "Sarah Thompson", "email": "sarah.thompson@example.com", "phone": "(717) 555-0111", "address": "107 Example Lane, Mechanicsburg, PA", "demo": true}, {"id": "demo-client-3", "name": "Michael Davis", "email": "michael.davis@example.com", "phone": "(717) 555-0112", "address": "114 Example Lane, Camp Hill, PA", "demo": true}, {"id": "demo-client-4", "name": "Emily Wilson", "email": "emily.wilson@example.com", "phone": "(717) 555-0113", "address": "121 Example Lane, Dillsburg, PA", "demo": true}, {"id": "demo-client-5", "name": "Robert Anderson", "email": "robert.anderson@example.com", "phone": "(717) 555-0114", "address": "128 Example Lane, Harrisburg, PA", "demo": true}, {"id": "demo-client-6", "name": "Jessica Brown", "email": "jessica.brown@example.com", "phone": "(717) 555-0115", "address": "135 Example Lane, York, PA", "demo": true}, {"id": "demo-client-7", "name": "Daniel Taylor", "email": "daniel.taylor@example.com", "phone": "(717) 555-0116", "address": "142 Example Lane, Boiling Springs, PA", "demo": true}, {"id": "demo-client-8", "name": "Ashley Moore", "email": "ashley.moore@example.com", "phone": "(717) 555-0117", "address": "149 Example Lane, New Kingstown, PA", "demo": true}, {"id": "demo-client-9", "name": "Christopher Martin", "email": "christopher.martin@example.com", "phone": "(717) 555-0118", "address": "156 Example Lane, Enola, PA", "demo": true}, {"id": "demo-client-10", "name": "Amanda Clark", "email": "amanda.clark@example.com", "phone": "(717) 555-0119", "address": "163 Example Lane, Chambersburg, PA", "demo": true}]; const seed={clients:structuredClone(demoClients),estimates:[],invoices:[],prices:[{name:'LVP Flooring Installation',unit:'sq. ft.',rate:3.5},{name:'Carpet Removal',unit:'sq. ft.',rate:.75},{name:'Interior Painting',unit:'sq. ft.',rate:3},{name:'Drywall Installation',unit:'sq. ft.',rate:3.1},{name:'Subfloor Replacement',unit:'sq. ft.',rate:6}]};let db, revision=0;const historyMessages={
 approved_change_order:['Approved change orders must stay unchanged in their original project.','Согласованные дополнительные работы должны сохраняться без изменений в исходном проекте.','Las órdenes de cambio aprobadas deben conservarse sin cambios en su proyecto original.'],
 signed_contract:['A signed contract must be preserved.','Необходимо сохранить подписанный договор без изменений.','El contrato firmado debe conservarse sin cambios.'],
 payment_history:['Recorded payments must be preserved.','Необходимо сохранить историю платежей.','Se debe conservar el historial de pagos.'],
 invalid_payment:['Check the payment date, amount and invoice balance.','Проверьте дату, сумму платежа и остаток по счёту.','Revise la fecha, el importe y el saldo de la factura.']
};
function historyMessage(code){return historyMessages[code]?.[{en:0,ru:1,es:2}[lang]]||code}
let projectFinanceCache=null;
function api(method, payload){const x=new XMLHttpRequest();x.open(method,method==='GET'?'/api/state?includeAppointmentVersions=true&includeProjectFinancials=true':'/api/state',false);x.setRequestHeader('X-Company-Id',ownerProfile.companyId);x.setRequestHeader('X-FoxFix','local');if(payload)x.setRequestHeader('Content-Type','application/json');x.send(payload?JSON.stringify(payload):null);if(x.status===401){location.replace('/');throw Error('Session expired')}if(x.status===422)throw Error(historyMessage(JSON.parse(x.responseText).error));if(x.status!==200)throw Error('SQLite: '+x.status+' '+x.responseText);const result=JSON.parse(x.responseText);
if(payload && result.materialIds){
 for(const [clientIndex,position,expenseId] of result.materialIds){
  payload.data.clients[clientIndex].expenses[position].id=expenseId;
 }
}
if(method==='GET' && result.data){trackAppointmentVersions(result.data,result.appointmentVersions);projectFinanceCache={revision:result.revision,company:ownerProfile.companyId,items:result.projectFinancials||{}};}
return result}try{const r=api('GET');revision=r.revision;db=r.data||{...structuredClone(seed),clients:[]};if(!db.company){const legacy={name:'Fox-Fix Remodel and Repair LLC',license:'PA201015',website:'foxfixremodel.com',color:'#e77827',documentLanguage:'en'};for(const k of ['estimates','invoices','contracts'])for(const d of db[k]||[])if(!d.companySnapshot)d.companySnapshot=structuredClone(legacy);db.company={...baseCompany(),...(ownerProfile.companyId==='legacy'&&r.data&&/fox.fix/i.test(ownerProfile.company)?{license:legacy.license,website:legacy.website}: {})};revision=api('PUT',{revision,data:db}).revision}}catch(e){document.getElementById('app').textContent='Database unavailable / База данных недоступна. Запустите приложение через Start Fox-Fix.command.';throw e}let page='Dashboard',draft=null;const $=id=>document.getElementById(id),esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),usd=n=>Number(n||0).toLocaleString('en-US',{style:'currency',currency:'USD'}),id=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,7),save=()=>{try{revision=api('PUT',{revision,data:db}).revision}catch(e){alert('SAVE FAILED / ДАННЫЕ НЕ СОХРАНЕНЫ. Export backup / Скачайте резервную копию. '+e.message);throw e}},sum=d=>d.items.reduce((s,x)=>s+(+x.qty||0)*(+x.rate||0),0)+materialsTotal(d)-(enabled(d,'discount')?(+d.discount||0):0)+(d.charges||[]).reduce((s,x)=>s+(+x.amount||0),0);function go(p){if(['Dashboard','Clients','Projects','Calendar','Expenses','Price Book','Estimates','Invoices','Contracts','Settings','ClientCard'].includes(p))projectQuickContext=null;if(p==='Dashboard'||p==='Expenses')refreshDashboardData();if(['Dashboard','Clients','Calendar','Expenses','Price Book','Projects','Estimates','Invoices','Contracts'].includes(p)){activeClient=null;activeProject=null;}if(p==='ClientCard')activeProject=null;page=p;render()}function render(){document.documentElement.lang=lang; $('workspaceLanguage').value=lang;$('workspaceLanguage').setAttribute('aria-label',t('Language'));$('workspaceLanguage').previousElementSibling.textContent=t('Language');refreshCompanySwitcher(); $('nav').innerHTML=['Dashboard','Clients','Projects','Calendar','Expenses','Price Book'].map(p=>`<button data-workspace-page="${p}" class="${(page===p||(p==='Projects'&&page==='ProjectCard')||(p==='Clients'&&['ClientCard','Editor','InvoiceEditor','ContractEditor'].includes(page)))?'active':''}" onclick="go('${p}')">${t(p)}</button>`).join('')+`<div class="nav-docs"><small>${t('Client documents')}</small><button data-workspace-page="Estimates" class="${page==='Estimates'?'active':''}" onclick="activeClient=null;go('Estimates')">${t('Estimates')}</button><button data-workspace-page="Invoices" class="${page==='Invoices'?'active':''}" onclick="activeClient=null;go('Invoices')">${t('Invoices')}</button><button data-workspace-page="Contracts" class="${page==='Contracts'?'active':''}" onclick="activeClient=null;go('Contracts')">${t('Contracts')}</button></div>`;updateBrand();let a=$('app');if(page==='Expenses'){businessLedger.render();return}if(page==='Calendar'){renderCalendar();return}if(page==='Settings'){companySettings();return}if(page==='Dashboard'){a.innerHTML=`<div class="top"><h1>${t("Business overview")}</h1><button onclick="newEstimate()">${t("+ New estimate")}</button></div><p class="muted">${t("Your private local workspace")}</p><div class="grid">${[['Clients',db.clients.length],['Estimates',db.estimates.length],['Quoted value',usd(db.estimates.reduce((s,d)=>s+sum(d),0))],['Invoices',db.invoices.length]].map(([n,v])=>`<div class="panel"><div class="muted">${t(n)}</div><div class="metric">${v}</div></div>`).join('')}</div>${statusAttentionSummary()}${dashboardCashChart()}`}else if(page==='Clients'){a.innerHTML=`<div class="top"><h1>${t("Clients")}</h1><button id="openClientForm" type="button" aria-haspopup="dialog" onclick="clientFormDialog()">${t("+ Add client")}</button></div><div class="panel"><label for="clientSearch">${t("Search clients")}</label><div class="client-search"><input id="clientSearch" type="search" autocomplete="off" placeholder="${t("Search by name, phone, email or address")}" value="${esc(clientSearch)}" oninput="clientSearch=this.value;renderClientResults()"><button class="secondary" onclick="clearClientSearch()">${t("Clear")}</button></div><div class="row" style="margin-bottom:12px"><button class="secondary" onclick="addDemoClients()">${t("Add 10 demo clients")}</button><button class="secondary" onclick="removeDemoClients()">${t("Remove demo clients")}</button></div><p class="muted" id="clientCount" aria-live="polite">${clientCountText()}</p><div class="scroll"><table class="clients-table" role="table"><thead role="rowgroup"><tr role="row"><th scope="col">${t("Name")}</th><th scope="col">${t("Email")}</th><th scope="col">${t("Phone")}</th><th scope="col">${t("Address")}</th><th scope="col"></th></tr></thead><tbody id="clientResults" role="rowgroup">${clientRows()}</tbody></table></div></div>`}else if(page==='Price Book'){a.innerHTML=`<h1>${t("Price Book")}</h1><p class="muted">${t("Starter rates are examples \u2014 adjust to your actual pricing.")}</p><div class="panel scroll"><table><tr><th>${t("Service")}</th><th>${t("Unit")}</th><th>${t("Rate ($)")}</th><th></th></tr>${db.prices.map((p,i)=>`<tr>${['name','unit','rate'].map(k=>`<td><input ${k==='rate'?'type="number" min="0" step=".01"':''} value="${esc(p[k])}" onchange="editPriceField(${i},'${k}',this)"></td>`).join('')}<td><button class="danger" aria-label="${esc(t('Delete'))}" title="${esc(t('Delete'))}" onclick="confirmPriceRemoval(${i})">${trashIcon()}</button></td></tr>`).join('')}</table><p><button onclick="savePriceChange('POST',null,{name:t('New service'),unit:'job',rateCents:0})">${t("+ Add service")}</button></p></div>`}else if(page==='Estimates'){a.innerHTML=`<div class="top"><h1>${t("Estimates")}</h1><button onclick="newEstimate()">${t("+ New estimate")}</button></div><div class="panel scroll">${estimateListTable()}</div>`}else if(page==='Invoices')invoicesPage();else if(page==='Projects')a.innerHTML=projectList();else if(page==='ProjectCard')projectCard();else if(page==='ClientCard')clientCard();else if(page==='InvoiceEditor')invoiceEditor();else if(page==='Editor')editor();else if(page==='Contracts')a.innerHTML=contractsList();else if(page==='ContractEditor')contractEditor();else if(page==='ContractTemplate')contractTemplate()}
function addDemoClients(){for(const c of demoClients)if(!db.clients.some(x=>x.id===c.id))db.clients.push(structuredClone(c));save();renderClientResults()}function removeDemoClients(){if(!confirm(t('Remove only demo clients?')))return;db.clients=db.clients.filter(c=>!c.demo||projects().some(p=>p.clientId===c.id));save();renderClientResults()}function matchingClients(){const q=clientSearch.trim().toLowerCase();const digits=q.replace(/\D/g,'');const phoneQuery=digits.length>0&&/^[+\d\s().-]+$/.test(q);return db.clients.map((c,i)=>({c,i})).filter(({c})=>!q||['name','email','phone','address'].some(k=>String(c[k]??'').toLowerCase().includes(q))||(phoneQuery&&String(c.phone??'').replace(/\D/g,'').includes(digits)))}function clientCountText(){return `${t('Showing')} ${matchingClients().length} ${t('of')} ${db.clients.length}`}function clientRows(){
 const matches=matchingClients();
 if(!matches.length)return `<tr role="row"><td role="cell" colspan="5" class="muted">${t('No clients found')}</td></tr>`;
 const fields=[['name','Name'],['email','Email'],['phone','Phone'],['address','Address']];
 return matches.map(({c,i})=>`<tr role="row" data-client-id="${esc(c.id)}">
  ${fields.map(([key,label])=>`<td role="cell" ${key==='phone'?'class="client-phone"':''}>
   ${key!=='name'?'<span class="contact-field-label" aria-hidden="true">'+esc(t(label))+'</span>':''}
   <span class="contact-field-value">${esc(c[key])}</span>
   ${key==='name'&&c.demo?` <small class="tag">${t('Demo')}</small>`:''}
  </td>`).join('')}
  <td role="cell" class="contact-actions"><div class="contact-action-group"><button type="button" class="client-open-button" onclick="openClientAt(${i})">${t('Open client')}</button>
   <button type="button" class="secondary client-action-icon" aria-label="${esc(t('Edit'))}" title="${esc(t('Edit'))}" onclick="editClient(${i})"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="m14 5 5 5M4 20l5-1L20 8a2 2 0 0 0-4-4L5 15z"/></svg></button>
   <button type="button" class="secondary client-action-icon client-delete-button" aria-label="${esc(t('Delete client'))}" title="${esc(t('Delete client'))}" data-id="${esc(c.id)}" onclick="requestDeleteClient(this.dataset.id)">${trashIcon()}</button></div></td>
 </tr>`).join('');
}
function renderClientResults(){$('clientResults').innerHTML=clientRows();$('clientCount').textContent=clientCountText()}function clearClientSearch(){clientSearch='';$('clientSearch').value='';renderClientResults();$('clientSearch').focus()}function scrollBehavior(){return window.matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'}function returnToClient(clientId){if(clientId===null)return;let row=Array.from(document.querySelectorAll('#clientResults tr[data-client-id]')).find(r=>r.dataset.clientId===String(clientId));if(!row){clientSearch='';$('clientSearch').value='';renderClientResults();row=Array.from(document.querySelectorAll('#clientResults tr[data-client-id]')).find(r=>r.dataset.clientId===String(clientId))}if(!row)return;row.classList.add('client-return-highlight');row.scrollIntoView({behavior:scrollBehavior(),block:'center',inline:'nearest'});row.querySelector('button')?.focus({preventScroll:true});setTimeout(()=>row.classList.remove('client-return-highlight'),3000)}function editClient(i){
 const client=db.clients[i];
 if(client)clientFormDialog(client);
}
Object.assign(dict,{'Delete client':'Удалить клиента','Delete client?':'Удалить клиента?','Client has linked records':'У клиента есть проекты, документы, расходы или финансовая история. Удаление недоступно.','Client deletion not confirmed. Reload and try again.':'Удаление не подтверждено. Обновите страницу и повторите попытку.'});
Object.assign(spanish,{'Delete client':'Eliminar cliente','Delete client?':'¿Eliminar cliente?','Client has linked records':'El cliente tiene proyectos, documentos, gastos o historial financiero. No se puede eliminar.','Client deletion not confirmed. Reload and try again.':'Eliminación sin confirmar. Recargue la página e inténtelo de nuevo.'});
function requestDeleteClient(cid){
 const matches=db.clients.filter(c=>String(c.id)===String(cid));
 if(matches.length!==1)return;
 const c=matches[0],expected=revision;
 foxDialog('Delete client?',`<p><strong>${esc(c.name)}</strong></p><p>${esc(t('This action cannot be undone.'))}</p>`,'Confirm deletion',()=>{
  const request=new XMLHttpRequest();
  try{
   request.open('DELETE','/api/v1/clients/'+encodeURIComponent(cid)+'?revision='+expected,false);
   request.setRequestHeader('X-FoxFix','local');
   request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
   request.send();
   if(request.status===401){location.replace('/');return false;}
   if(request.status!==200){
    const detail=JSON.parse(request.responseText).detail;
    alert(t(detail==='Client has linked records'?'Client has linked records':'Client deletion not confirmed. Reload and try again.'));
    return false;
   }
   const state=api('GET');db=state.data;revision=state.revision;
   if(page==='Clients')renderClientResults();else go('Clients');
   return true;
  }catch{alert(t('Client deletion not confirmed. Reload and try again.'));return false;}
 },true);
}
let pendingContactCreate=null;

function writeResource(method, path, fields={}, expected=revision, version, requestKey) {
 const xhr=new XMLHttpRequest();
 try {
  xhr.open(method,'/api/v1/'+path+(method==='DELETE'?'?revision='+expected:''),false);
  xhr.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  xhr.setRequestHeader('X-FoxFix','local');
  xhr.setRequestHeader('Content-Type','application/json');
  if(version)xhr.setRequestHeader('If-Match',version);
  if(requestKey)xhr.setRequestHeader('Idempotency-Key',requestKey);
  xhr.send(method==='DELETE'?null:JSON.stringify({...fields,revision:expected}));
  if(xhr.status===401){location.replace('/');return false;}
  if(xhr.status===412 && version){
   alert(({ru:'Встреча изменилась. Скопируйте свои правки, закройте форму и обновите календарь.',
    es:'La cita cambió. Copie sus cambios, cierre el formulario y actualice el calendario.',
    en:'The appointment changed. Copy your edits, close the form and refresh the calendar.'})[lang]);
   return false;
  }
  if(xhr.status<200 || xhr.status>=300)throw Error();
  const state=api('GET');
  db=state.data;revision=state.revision;
  return true;
 } catch {
  alert(({ru:'Сохранение не подтверждено. Обновите страницу и проверьте данные.',es:'Guardado sin confirmar. Actualice la página y revise los datos.',en:'Save not confirmed. Reload and check your changes.'})[lang]+' ('+xhr.status+')');
  return false;
 }
}
function clientFormDialog(client,onSaved) {
 const fields=[
  ['Name','text','name'],['Email','text','email'],
  ['Phone','tel','tel'],['Address','text','street-address']
 ];
 const body=`<form id="clientForm">
  <div class="client-form-fields">
   ${fields.map(([name,type,autocomplete])=>`<div>
    <label for="c${name}">${t(name)}</label>
    <input id="c${name}" type="${type}" autocomplete="${autocomplete}" value="${esc(client?.[name.toLowerCase()]||'')}" ${name==='Name'?'required':''} ${name==='Email'?'inputmode="email"':''}>
   </div>`).join('')}
   ${clientLanguageSelect('cLanguage',client?.language)}
  </div>
  <p id="clientFormError" role="alert" hidden></p>
 </form>`;
 let clientId=client?.id ?? null;
 let attempt;
 const dialog=foxDialog(client?'Edit client':'Add client',body,client?'Save changes':'Add client',
  null,false,{focusTitle:true,form:'clientForm'});
 dialog.classList.add('client-form-dialog');
 const confirm=$('foxConfirm');
 $('clientForm').onsubmit=event=>{
  event.preventDefault();
  const error=$('clientFormError');
  error.hidden=true;
  const contact=Object.fromEntries(fields.map(([name])=>[name.toLowerCase(),$('c'+name).value.trim()]));
  contact.language=$('cLanguage').value;
  if(!contact.name){
   error.textContent=t('Enter a name');
   error.hidden=false;
   $('cName').focus();
   return;
  }

  if(clientId!==null){
   if(!writeResource('PATCH','clients/'+encodeURIComponent(clientId),contact))return;
  }else{
   const fingerprint=JSON.stringify(contact);
   if(!attempt || attempt!==pendingContactCreate){
    attempt=pendingContactCreate?.fingerprint===fingerprint
     ? pendingContactCreate
     : {key:crypto.randomUUID(),revision,contact,fingerprint};
   }
   pendingContactCreate=attempt;
   const created=createClient(attempt,error);
   if(!created)return;
   if(attempt.fingerprint!==fingerprint){
    // The retry saved the original submission. Keep the later edits in the dialog.
    clientId=created.id;
    $('foxDialogTitle').textContent=t('Edit client');
    confirm.textContent=t('Save changes');
    renderClientResults();
    return;
   }
  }
  dialog.close();
  if(onSaved){onSaved();return;}
  renderClientResults();
  returnToClient(clientId);
 };
}

function createClient(attempt,error) {
 const request=new XMLHttpRequest();
 try{
  request.open('POST','/api/v1/clients',false);
  request.setRequestHeader('X-FoxFix','local');
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.setRequestHeader('Idempotency-Key',attempt.key);
  request.setRequestHeader('Content-Type','application/json');
  request.send(JSON.stringify({revision:attempt.revision,...attempt.contact}));
  if(request.status===401){location.replace('/');return;}
  if(request.status===409 || request.status===422)pendingContactCreate=null;
  if(request.status===409){
   const state=api('GET');
   if(state.data){db=state.data;revision=state.revision;}
  }
  if(request.status!==201)throw Error(String(request.status));
  const created=JSON.parse(request.responseText).item;
  const state=api('GET');
  db=state.data;revision=state.revision;
  pendingContactCreate=null;
  return created;
 }catch{
  const messages={
   ru:'Сохранение не подтверждено. Проверьте поля и повторите сохранение.',
   es:'Guardado sin confirmar. Revise los campos e intente guardar de nuevo.',
   en:'Save not confirmed. Check the fields and try saving again.'
  };
  error.textContent=messages[lang]+' ('+(request.status||'network')+')';
  error.hidden=false;
 }
}
function savePriceChange(method,index,fields,expected=revision){
 const request=new XMLHttpRequest();
 const row=index===null?'':'/rows/'+index;
 const url='/api/v1/price-book'+row+(method==='DELETE'?'?revision='+expected:'');
 try{
  request.open(method,url,false);
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.setRequestHeader('X-FoxFix','local');
  request.setRequestHeader('Content-Type','application/json');
  request.send(method==='DELETE'?null:JSON.stringify({revision,...fields}));
  if(request.status===401){location.replace('/');return}
  if(request.status!==200&&request.status!==201)throw Error();
  const result=JSON.parse(request.responseText);
  revision=result.revision;
  if(method==='PATCH'){db.prices[index]=result.item;return}
  if(method==='POST')db.prices.push(result.item);
  else db.prices.splice(index,1);
  render();
 }catch{
  alert(({en:'Price change not confirmed. Refresh the price book before retrying.',ru:'Изменение расценки не подтверждено. Обновите справочник и повторите попытку.',es:'Cambio de tarifa sin confirmar. Actualice el catálogo antes de reintentar.'})[lang]);
  const state=api('GET');db=state.data;revision=state.revision;render();
 }
}
function editPriceField(index,key,input){
 if(!input.checkValidity()||(key==='name'&&!input.value.trim())||(key==='rate'&&input.value==='')){
  input.value=db.prices[index][key];return;
 }
 savePriceChange('PATCH',index,key==='rate'?{rateCents:cents(input.value)}:{[key]:input.value});
}
function confirmPriceRemoval(index){
 const expected=revision;
 foxDialog('Delete',`<p>${esc(db.prices[index].name)}</p><p>${t('This action cannot be undone.')}</p>`,
  'Confirm deletion',()=>savePriceChange('DELETE',index,{},expected),true);
}
// Status decisions are explicit; financial eligibility is determined by the saved status.
const editableStatuses={
 estimate:['Draft','Sent','Accepted','Declined'],
 invoice:['Draft','Unpaid','Sent'],
 contract:['Draft','Sent','Awaiting Signature'],
 change:['Draft','Sent'],
 project:['Planned','In Progress','On Hold','Completed','Cancelled']
};
const statusCopy={
 en:{choose:'Select a status',required:'Choose a status before saving.',estimate:'Not counted as an accepted estimate in the project budget. Review the status after the customer decides.',contract:'Not counted as a signed contract in the project budget. Record signing when confirmed.',change:'Not included in the project budget until approved. Review the status after the customer decides.',invoiceDraft:'Draft: excluded from billed and outstanding invoice totals. Issue the invoice when ready.',invoiceOpen:'Payment is still due. The issued invoice is included in the unpaid balance; record payment when received.',project:'Review the project status. The project status itself does not change financial totals.',attention:'Statuses requiring attention',summary:'Pending estimates, contracts and change orders do not add to the agreed budget. Draft invoices are not billed; issued invoices are included in unpaid balances.'},
 ru:{choose:'Выберите статус',required:'Выберите статус перед сохранением.',estimate:'Смета не учтена как принятая в бюджете проекта. Обновите статус после решения клиента.',contract:'Договор не учтён как подписанный в бюджете проекта. Зафиксируйте подписание после подтверждения.',change:'Допработа не включена в бюджет до утверждения. Обновите статус после решения клиента.',invoiceDraft:'Черновик не включён в выставленные счета и задолженность по ним. Выставьте счёт, когда он готов.',invoiceOpen:'Ожидается оплата. Выставленный счёт учтён в задолженности; внесите оплату после получения.',project:'Проверьте статус проекта. Сам статус проекта не меняет финансовые итоги.',attention:'Статусы, требующие внимания',summary:'Неутверждённые сметы, договоры и допработы не увеличивают согласованную стоимость. Черновики счетов не выставлены; выставленные счета учтены в задолженности.'},
 es:{choose:'Seleccione un estado',required:'Seleccione un estado antes de guardar.',estimate:'No se incluye como presupuesto aceptado en el importe del proyecto. Revise el estado tras la decisión del cliente.',contract:'No se incluye como contrato firmado en el importe del proyecto. Registre la firma cuando se confirme.',change:'No se incluye en el importe del proyecto hasta su aprobación. Revise el estado tras la decisión del cliente.',invoiceDraft:'Borrador: excluido de los importes facturados y pendientes. Emita la factura cuando esté lista.',invoiceOpen:'Pago pendiente. La factura emitida se incluye en el saldo pendiente; registre el pago cuando lo reciba.',project:'Revise el estado del proyecto. El estado del proyecto no cambia los totales financieros.',attention:'Estados que requieren atención',summary:'Los presupuestos, contratos y cambios pendientes no aumentan el importe acordado. Los borradores de factura no se facturan; las facturas emitidas se incluyen en los saldos pendientes.'}
};
function statusWords(){return statusCopy[lang]||statusCopy.en}
function statusReminder(kind,status){
 const w=statusWords();
 if(!status)return w.required;
 if(kind==='estimate')return ['Accepted','Declined'].includes(status)?'':w.estimate;
 if(kind==='contract')return ['Signed','Cancelled'].includes(status)?'':w.contract;
 if(kind==='change')return ['Approved','Declined'].includes(status)?'':w.change;
 if(kind==='invoice')return status==='Draft'?w.invoiceDraft:['Paid','Cancelled','Void'].includes(status)?'':w.invoiceOpen;
 if(kind==='project')return ['In Progress','Completed','Cancelled'].includes(status)?'':w.project;
 return '';
}
function statusReminderHTML(kind,status,id=''){
 const note=statusReminder(kind,status);
 if(!id&&!note)return '';
 return `<small class="status-reminder noprint"${id?` id="${id}" aria-live="polite"`:''}${note?'':' hidden'}>${esc(note)}</small>`;
}
function updateStatusReminder(kind,id,value){
 const note=$(id+'Note');
 if(note){note.textContent=statusReminder(kind,value);note.hidden=!note.textContent;}
}
function statusField(kind,id,value,change='',reminderStatus=value){
 const allowed=editableStatuses[kind],selected=allowed.includes(value)?value:'';
 const noteStatus=selected?reminderStatus:'';
 const onChangeStatus=kind==='invoice'?'this.value?invStatus(invoiceDraft):this.value':'this.value';
 return `<label for="${id}">${t('Status')} *</label><select id="${id}" required aria-describedby="${id}Note" onchange="${change}updateStatusReminder('${kind}','${id}',${onChangeStatus})"><option value="" disabled ${selected?'':'selected'}>${esc(statusWords().choose)}</option>${allowed.map(s=>`<option value="${s}" ${selected===s?'selected':''}>${esc(t(s))}</option>`).join('')}</select>${statusReminderHTML(kind,noteStatus,id+'Note')}`;
}
function requireStatus(kind,value,id){
 if(editableStatuses[kind].includes(value))return true;
 const field=$(id);
 if(field&&typeof field.reportValidity==='function')field.reportValidity();
 else alert(statusWords().required);
 return false;
}
function statusAttentionSummary(scoped=null,links=true){
 const data=scoped||{estimates:db.estimates,invoices:db.invoices,contracts:contracts(),changes:projects().flatMap(changeOrders),projects:projects()};
 const groups=[
  ['estimate','Estimates',data.estimates||[],'Estimates'],
  ['contract','Contracts',data.contracts||[],'Contracts'],
  ['change','Change Orders',data.changes||[],'Projects'],
  ['invoice','Invoices',data.invoices||[],'Invoices'],
  ['project','Projects',data.projects||[],'Projects']
 ];
 const rows=groups.flatMap(([kind,label,records,pageName])=>{
  const count=records.filter(r=>statusReminder(kind,kind==='invoice'?invStatus(r):r.status)).length;
  if(!count)return [];
  return [links?`<button type="button" class="secondary" onclick="go('${pageName}')">${esc(t(label))}: <b>${count}</b></button>`:`<span>${esc(t(label))}: <b>${count}</b></span>`];
 });
 return rows.length?`<section class="status-attention panel noprint"><h3>${esc(statusWords().attention)}</h3>${links?`<p class="muted">${esc(statusWords().summary)}</p>`:''}<div class="status-attention-items">${rows.join('')}</div></section>`:'';
}

function newEstimate(){draft={id:crypto.randomUUID(),project:'',client:'',address:'',items:[],materials:0,markup:0,discount:0,deposit:30,notes:'',status:''};if(activeClient){const c=db.clients.find(x=>x.id===activeClient);if(c)Object.assign(draft,{clientId:c.id,client:c.name,address:c.address})}go('Editor')}function edit(i){const matches=db.estimates.filter(x=>String(x.id)===String(i));if(matches.length!==1)return;draft=structuredClone(matches[0]);draft.clientId=draft.clientId||clientFor(draft)?.id||'';go('Editor')}function field(k,label,type='text'){return `<div><label>${t(label)}</label><input type="${type}" value="${esc(draft[k])}" oninput="draft['${k}']=this.value;totals()"></div>`}function trashIcon(){
 return `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7"
   stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
   <path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 10v6m4-6v6"/>
  </svg>`;
}
function deleteControlContent(label){
 return `${trashIcon()}<span class="delete-control-label">${esc(label)}</span>`;
}
function estimateTrashButton(label, action) {
 const name=esc(label);
 return `<button type="button" class="estimate-trash" aria-label="${name}" title="${name}" onclick="${action}">${trashIcon()}</button>`;
}
Object.assign(dict,{'Remove work item':'Удалить работу','Remove charge':'Удалить расход','Remove term':'Удалить условие'});
Object.assign(spanish,{'Remove work item':'Eliminar trabajo','Remove charge':'Eliminar cargo','Remove term':'Eliminar condición'});
function estimateItemEditor(){
 const fields=[['name','Description'],['qty','Qty'],['unit','Unit'],['rate','Rate']];
 const headers=[...fields.map(([,label])=>label),'Amount'];
 const records=draft.items.map((item,index)=>({
  values:[...fields.map(([key,label])=>`<input aria-label="${esc(t(label))}" value="${esc(item[key])}"
   ${key==='qty'||key==='rate'?'type="number" step=".01" inputmode="decimal"':''}
   oninput="draft.items[${index}]['${key}']=this.value;totals()">
   ${key==='name'&&lang==='ru'&&t(item[key])!==item[key]?`<small class="muted">${esc(t(item[key]))}</small>`:''}`),
   `<span id="line${index}"></span>`],
  actions:estimateTrashButton(t('Remove work item'), `draft.items.splice(${index},1);editor()`)
 }));
 return recordTable(headers,records,'estimate-work-table');
}
function editor(){$('app').innerHTML=`<div class="top estimate-editor-heading"><h1>${t("Estimate builder")}</h1><button class="secondary estimate-editor-back" onclick="returnClient('Estimates')"><span aria-hidden="true">←</span> ${t("Back")}</button></div><div class="panel document-editor-panel estimate-panel"><h3>${t("Customer & project")}</h3><label>${t("Choose existing client")}</label><select onchange="pickClient(this.value)"><option value="">${t("Select client")}</option>${db.clients.filter(c=>!activeClient||c.id===activeClient).map(c=>`<option value="${c.id}">${esc(c.name)}</option>`).join('')}</select><p></p><div class="grid estimate-customer">${field('client','Client name')}${field('address','Property address')}${field('project','Project name')}</div></div><div class="panel document-editor-panel estimate-panel"><h3>${t("Scope of work")}</h3>${estimateItemEditor()}<div class="form-actions estimate-service"><select id="service" aria-label="${esc(t("Price Book"))}">${db.prices.map((p,i)=>`<option value="${i}">${esc(t(p.name))}</option>`).join('')}</select><div class="estimate-service-actions"><button onclick="addLine()">${t("+ Add service")}</button><button class="secondary" onclick="draft.items.push({name:'Custom work',qty:1,unit:'job',rate:0});editor()">${t("Custom")}</button></div></div></div><div class="panel document-editor-panel estimate-panel"><h3>${t("Pricing & terms")}</h3><div id="estimatePricingFields">${pricingEditor()}</div>${statusField('estimate','estimateStatus',draft.status,'draft.status=this.value;')}<p class="total" id="total"></p><p class="right muted" id="dep"></p><div class="form-actions estimate-document-actions"><button onclick="if(storeEstimate())returnClient('Estimates')">${t("Save estimate")}</button><button class="secondary" onclick="preview(draft,'ESTIMATE')">${t("Preview / PDF")}</button><button class="secondary" onclick="makeInvoice()">${t("Create invoice")}</button></div></div>`;totals()}function pickClient(i){let c=db.clients.find(x=>x.id===i);if(c){draft.clientId=c.id;draft.client=c.name;draft.address=c.address;draft.documentLanguage=c.language||company().documentLanguage;editor()}}function addLine(){let p=db.prices[+$('service').value];if(p){draft.items.push({...p,qty:1});editor()}}let estimateTotalTimer;
function totals({keepDisplay=false}={}){
 const total=$('total'),deposit=$('dep');
 if(!total)return;
 draft.items.forEach((x,i)=>$('line'+i).textContent=usd(x.qty*x.rate));
 clearTimeout(estimateTotalTimer);
 if(!keepDisplay){total.textContent='…';deposit.textContent='';}
 estimateTotalTimer=setTimeout(()=>{
  if(!total.isConnected)return;
  try{
   const pricing=estimatePreviewTotals(draft);
   total.textContent=usd(dollars(pricing.totalCents));
   deposit.textContent=enabled(draft,'deposit')?t('Deposit: ')+usd(dollars(pricing.depositCents)):'';
  }catch{
   total.textContent=({en:'Check estimate amounts',ru:'Проверьте суммы сметы',es:'Revise los importes del presupuesto'})[lang];
  }
 },150);
}
function storeEstimate(){if(!requireStatus('estimate',draft.status,'estimateStatus'))return false;draft.companySnapshot ||= structuredClone(company());draft.documentLanguage ||= db.clients.find(c=>c.id===draft.clientId)?.language||company().documentLanguage;if(activeClient)draft.clientId=activeClient;if(draft.projectId&&!projects().some(p=>p.id===draft.projectId&&p.clientId===draft.clientId))draft.projectId='';if(!draft.client.trim()||!draft.project.trim()){alert(t('Enter client and project'));return false}const request=new XMLHttpRequest();
 try{
  request.open('PUT','/api/v1/estimates/'+encodeURIComponent(draft.id),false);
  request.setRequestHeader('X-FoxFix','local');
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.setRequestHeader('Content-Type','application/json');
  request.send(JSON.stringify({revision,item:draft}));
  if(request.status===401){location.replace('/');return false}
  if(request.status!==200)throw Error();
  const result=JSON.parse(request.responseText),index=db.estimates.findIndex(e=>e.id===draft.id);
  if(index<0)db.estimates.push(result.item);else db.estimates[index]=result.item;
  revision=result.revision;return true;
 }catch{
  alert(({en:'Estimate not saved. Check the amounts and reopen the latest version before retrying.',ru:'Смета не сохранена. Проверьте суммы и откройте актуальную версию перед повтором.',es:'Presupuesto sin guardar. Revise los importes y abra la versión actual antes de reintentar.'})[lang]);
  return false;
 }
}
const estimateQuotes=new WeakMap();
function estimatePreviewTotals(d){
 const {items,materials,markup,materialsMode,discount,charges,deposit,hiddenFields}=d;
 const payload=JSON.stringify({items,materials,markup,materialsMode,discount,charges,deposit,hiddenFields});
 const cached=estimateQuotes.get(d);
 if(cached?.payload===payload)return cached.pricing;
 const request=new XMLHttpRequest();
 request.open('POST','/api/v1/estimates/preview-totals',false);
 request.setRequestHeader('Content-Type','application/json');
 request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
 request.setRequestHeader('X-FoxFix','local');
 request.send(payload);
 if(request.status===401)location.replace('/');
 if(request.status!==200)throw Error('Invalid estimate totals');
 const pricing=JSON.parse(request.responseText);
 estimateQuotes.set(d,{payload,pricing});
 return pricing;
}
function preview(d,kind){
 let pricing;
 if(kind==='ESTIMATE'){
  if(d===draft&&page==='Editor'&&!requireStatus('estimate',d.status,'estimateStatus'))return;
  try{pricing=estimatePreviewTotals(d)}catch{
   alert(({en:'Could not calculate the estimate. Check the amounts and deposit.',ru:'Не удалось рассчитать смету. Проверьте суммы и предоплату.',es:'No se pudo calcular el presupuesto. Revise los importes y el anticipo.'})[lang]);return;
  }
 }
$('app').innerHTML=`<div class="row noprint"><button class="secondary" onclick="render()">${t("Back")}</button><button class="desktop-print" onclick="window.print()">${t("Print / Save as PDF")}</button><button class="secondary" id="shareEstimate">${t("Share PDF")}</button><button class="secondary" id="downloadEstimate">${t("Download PDF")}</button>${kind==='INVOICE'?invoicePreviewDeleteAction(d.id):''}<span id="shareStatus" class="muted" role="status"></span></div>${statusReminderHTML(kind==='ESTIMATE'?'estimate':'invoice',kind==='ESTIMATE'?d.status:invStatus(d))}<div class="panel"><div class="top"><div>${companyHeader(d)}</div><h2>${dt(d,kind)}</h2></div><hr><p>${dt(d,"Prepared for")}: <b>${esc(d.client)}</b><br>${esc(d.address)}</p><h2>${esc(d.project)}</h2><table><tr><th>${dt(d,"Description")}</th><th>${dt(d,"Quantity")}</th><th>${dt(d,"Rate")}</th><th>${dt(d,"Amount")}</th></tr>${d.items.map(x=>`<tr><td>${esc(x.name)}</td><td>${esc(x.qty)} ${esc(x.unit)}</td><td>${usd(x.rate)}</td><td>${usd(x.qty*x.rate)}</td></tr>`).join('')}${priceRows(d).map(x=>`<tr><td colspan="3">${esc(dt(d,x[0]))}</td><td>${esc(documentPrice(d,x[1]))}</td></tr>`).join('')}</table><p class="total">${dt(d,"Total")}: ${usd(pricing?dollars(pricing.totalCents):sum(d))}</p>${kind==='ESTIMATE'&&enabled(d,'deposit')?`<p class="right">${dt(d,"Deposit")} (${esc(d.deposit)}%): ${usd(dollars(pricing.depositCents))}</p>`:''}${enabled(d,'notes')&&d.notes?`<p style="white-space:pre-wrap">${esc(d.notes)}</p>`:''}${(d.terms||[]).filter(x=>x.text.trim()).map(x=>`<p style="white-space:pre-wrap">${esc(x.text)}</p>`).join('')}<p>${dt(d,"Thank you for your business!")}</p></div>`;bindPreviewPdf(d,kind,pricing)}
Object.assign(dict,{"Share":"Поделиться","Show field":"Добавить поле","Hide field":"Убрать поле","Add charge":"Добавить расход","Add term":"Добавить условие","Charge description (English)":"Название расхода (на английском)","Term (English)":"Условие (на английском)","Remove":"Удалить","Copy text":"Копировать текст","Share unavailable":"Системное меню недоступно. Скопируйте текст или сохраните PDF через печать.","Copied":"Текст скопирован","Share as text":"Поделиться текстом"});
const pricingFields=[['materials','Material cost ($)','number'],['markup','Material markup (%)','number'],['discount','Discount ($)','number'],['deposit','Deposit (%)','number'],['notes','Notes / scope exclusions','text']];
function enabled(d,k){return !(d.hiddenFields||[]).includes(k)}
const materialStatuses={__proto__:null,included:'Included',excluded:'Not included'};
Object.assign(dict,{'Materials in estimate':'Материалы в смете','Price separately':'Отдельной строкой','Included in work price':'Включено в стоимость работ','Not included in estimate':'Не включено в смету','Hidden materials':'Материалы скрыты'});
Object.assign(spanish,{'Materials in estimate':'Materiales en el presupuesto','Price separately':'Cobrar por separado','Included in work price':'Incluidos en el precio del trabajo','Not included in estimate':'No incluidos en el presupuesto','Hidden materials':'Materiales ocultos'});
Object.assign(docWords.ru,{Included:'Включено','Not included':'Не включено'});
Object.assign(docWords.es,{Included:'Incluidos','Not included':'No incluidos'});

function estimateMaterialsPicker(d){
 const mode=materialStatuses[d.materialsMode]?d.materialsMode:enabled(d,'materials')?'priced':'hidden';
 const options=[['priced','Price separately'],['included','Included in work price'],['excluded','Not included in estimate']];
 if(mode==='hidden')options.unshift(['hidden','Hidden materials']);
 return `<div class="estimate-pricing-wide"><label for="estimateMaterialsMode">${t('Materials in estimate')}</label>
  <select id="estimateMaterialsMode" onchange="setEstimateMaterialsMode(this.value)">
   ${options.map(([value,label])=>`<option value="${value}" ${mode===value?'selected':''}>${t(label)}</option>`).join('')}
  </select></div>`;
}
function setEstimateMaterialsMode(mode){
 draft.materialsMode=mode;
 draft.hiddenFields=(draft.hiddenFields||[]).filter(field=>field!=='materials');
 refreshEstimatePricing();
 $('estimateMaterialsMode').focus({preventScroll:true});
}
function materialsTotal(d){
 if(d.materialsMode==='included'||d.materialsMode==='excluded'||!enabled(d,'materials'))return 0;
 return (+d.materials||0)*(1+(enabled(d,'markup')?(+d.markup||0):0)/100);
}
function priceRows(d){
 const materialStatus=materialStatuses[d.materialsMode];
 const materials=materialStatus?[['Materials',materialStatus]]:enabled(d,'materials')?[['Materials',materialsTotal(d)]]:[];
 return [...materials,...(d.charges||[]).map(x=>[x.name||'Additional charge',+x.amount||0]),...(enabled(d,'discount')?[['Discount',-(+d.discount||0)]]:[])];
}
function documentPrice(d,value){return typeof value==='number'?usd(value):dt(d,value)}
function refreshEstimatePricing(){
 const fields=$('estimatePricingFields');
 const x=window.scrollX,y=window.scrollY;
 fields.innerHTML=pricingEditor();
 totals({keepDisplay:true});
 window.scrollTo(x,y);
}
function toggleField(k){if(k==='materials')draft.materialsMode='priced';draft.hiddenFields=draft.hiddenFields||[];if(enabled(draft,k))draft.hiddenFields.push(k);else draft.hiddenFields=draft.hiddenFields.filter(x=>x!==k);refreshEstimatePricing()}
function pricingEditor(){
 const fields=materialStatuses[draft.materialsMode]?pricingFields.filter(([key])=>key!=='materials'&&key!=='markup'):pricingFields;
 const visible=fields.filter(([key])=>enabled(draft,key)).map(([key,label,type])=>{
  const inputId='estimatePricing-'+key;
  const input=key==='notes'
   ?`<textarea class="estimate-notes" id="${inputId}" oninput="draft.notes=this.value">${esc(draft.notes)}</textarea>`
   :`<input id="${inputId}" type="${type}" value="${esc(draft[key])}" oninput="draft['${key}']=this.value;totals()">`;
  return `<div${key==='notes'?' class="estimate-pricing-wide"':''}>
   <label for="${inputId}">${t(label)}</label>
   <div class="pricing-field">${input}${estimateTrashButton(t('Hide field')+' · '+t(label),`toggleField('${key}')`)}</div>
  </div>`;
 }).join('');
 const hidden=fields.filter(([key])=>!enabled(draft,key)).map(([key,label])=>
  `<button type="button" class="secondary" onclick="toggleField('${key}')">+ ${t(label)}</button>`).join('');
 const charges=(draft.charges||[]).map((charge,index)=>`<div class="pricing-extra pricing-charge">
  <input aria-label="${esc(t('Charge description (English)'))}" placeholder="${esc(t('Charge description (English)'))}"
   value="${esc(charge.name)}" oninput="draft.charges[${index}].name=this.value">
  <input type="number" aria-label="${esc(t('Amount'))}" step=".01" value="${esc(charge.amount)}"
   oninput="draft.charges[${index}].amount=this.value;totals()">
  ${estimateTrashButton(t('Remove charge'),`draft.charges.splice(${index},1);refreshEstimatePricing()`)}
 </div>`).join('');
 const terms=(draft.terms||[]).map((term,index)=>`<div class="pricing-extra">
  <textarea aria-label="${esc(t('Term (English)'))}" placeholder="${esc(t('Term (English)'))}"
   oninput="draft.terms[${index}].text=this.value">${esc(term.text)}</textarea>
  ${estimateTrashButton(t('Remove term'),`draft.terms.splice(${index},1);refreshEstimatePricing()`)}
 </div>`).join('');
 return `<div class="grid estimate-pricing">${estimateMaterialsPicker(draft)}${visible}</div>
  ${hidden?`<p class="row">${hidden}</p>`:''}${charges}${terms}
  <p class="row">
   <button type="button" class="secondary" onclick="(draft.charges??=[]).push({name:'',amount:0});refreshEstimatePricing()">+ ${t('Add charge')}</button>
   <button type="button" class="secondary" onclick="(draft.terms??=[]).push({text:''});refreshEstimatePricing()">+ ${t('Add term')}</button>
  </p>`;
}
function documentText(d,kind){return [company(d).name,companyLine(d),kind,'Prepared for: '+d.client,d.address,d.project,...d.items.map(x=>`${x.name}: ${x.qty} ${x.unit} × ${usd(x.rate)} = ${usd(x.qty*x.rate)}`),...priceRows(d).map(x=>x[0]+': '+documentPrice(d,x[1])),'Total: '+usd(sum(d)),...(kind==='ESTIMATE'&&enabled(d,'deposit')?[`Deposit (${d.deposit}%): ${usd(sum(d)*(+d.deposit||0)/100)}`]:[]),...(enabled(d,'notes')&&d.notes?[d.notes]:[]),...(d.terms||[]).map(x=>x.text).filter(Boolean)].join('\n')}
Object.assign(dict,{'Share PDF':'Поделиться PDF','Download PDF':'Скачать PDF','PDF downloaded. Attach it to Mail or Messages.':'PDF скачан. Прикрепите его в Mail или Messages.','Could not create PDF.':'Не удалось создать PDF.'});
function makePDF(d,kind,logoImage=null,pricing=null){
 if(kind==='ESTIMATE'&&!pricing)pricing=estimatePreviewTotals(d);
 const W=612,H=792,S=2,pages=[];let canvas,ctx,y;
 function text(s,x,yy,size=11,bold=false,color='#172435'){ctx.font=`${bold?'bold ':''}${size}px Arial`;ctx.fillStyle=color;ctx.fillText(String(s??''),x,yy)}
 function wrap(s,width,size=11,bold=false){ctx.font=`${bold?'bold ':''}${size}px Arial`;let out=[];for(const line of String(s??'').split('\n')){let a='';for(const word of line.split(/\s+/)){if(a&&ctx.measureText(a+' '+word).width>width){out.push(a);a=''}if(ctx.measureText(word).width>width){for(const ch of word){if(ctx.measureText(a+ch).width>width){out.push(a);a=''}a+=ch}}else a+=(a?' ':'')+word}out.push(a)}return out}
 function line(){ctx.strokeStyle='#d3dbe5';ctx.beginPath();ctx.moveTo(42,y);ctx.lineTo(570,y);ctx.stroke();y+=12}
 function start(){canvas=document.createElement('canvas');canvas.width=W*S;canvas.height=H*S;ctx=canvas.getContext('2d');ctx.scale(S,S);ctx.fillStyle='white';ctx.fillRect(0,0,W,H);const co=company(d);let yy=42;if(logoImage){const sc=Math.min(82/logoImage.width,44/logoImage.height);ctx.drawImage(logoImage,42,30,logoImage.width*sc,logoImage.height*sc);yy=89;}for(const l of wrap(co.name,360,16,true)){text(l,42,yy,16,true,co.color);yy+=19}for(const l of wrap(companyLine(d),360,9)){text(l,42,yy,9);yy+=12}text(dt(d,kind),420,54,12,true);y=Math.max(106,yy+8);line()}
 function finish(){text(company(d).name,42,763,9,false,'#68798e');text(dt(d,'Page')+' '+(pages.length+1),522,763,9,false,'#68798e');pages.push(Uint8Array.from(atob(canvas.toDataURL('image/jpeg',.94).split(',')[1]),c=>c.charCodeAt(0)))}
 function space(h){if(y+h>735){finish();start()}}
 function para(s,size=11,bold=false){for(const l of wrap(s,528,size,bold)){space(size+5);text(l,42,y+size,size,bold);y+=size+5}y+=6}
 function head(){space(26);text(dt(d,'Description'),42,y+12,10,true);text(dt(d,'Quantity'),322,y+12,10,true);text(dt(d,'Rate'),418,y+12,10,true);text(dt(d,'Amount'),504,y+12,10,true);y+=22;line()}
 function row(desc,qty,rate,amount){let columns=[wrap(desc,270),wrap(qty,90),wrap(rate,80),wrap(amount,85)];let n=Math.max(...columns.map(a=>a.length));for(let i=0;i<n;i++){if(y+16>735){finish();start();head()}columns.forEach((a,j)=>{if(a[i]!==undefined)text(a[i],[42,322,418,504][j],y+11)});y+=16}y+=4;line()}
 start();if(d.contractMeta){para('HOME IMPROVEMENT CONTRACT',17,true);if(d.contractMeta.status==='Draft')para('DRAFT — FOR REVIEW ONLY',12,true);para(dt(d,'Prepared for')+': '+d.client,12,true);para(d.address);para(d.project,15,true);for(const [k,v] of d.contractMeta.sections){space(42);para(k,12,true);para(v||'Not specified')}finish()}else{para(dt(d,'Prepared for')+': '+d.client,12,true);para(d.address);para(d.project,17,true);head();for(const x of d.items)row(x.name,`${x.qty} ${x.unit}`,usd(x.rate),usd(x.qty*x.rate));for(const x of priceRows(d))row(dt(d,x[0]),'','',documentPrice(d,x[1]));space(65);ctx.fillStyle='#142235';ctx.fillRect(42,y,528,36);text(dt(d,d.invoiceMeta?'AMOUNT DUE':'TOTAL')+': '+usd(pricing?dollars(pricing.totalCents):sum(d)),54,y+24,17,true,'#ffffff');y+=48;if(kind==='ESTIMATE'&&enabled(d,'deposit'))para(`${dt(d,"Deposit")} (${d.deposit}%): ${usd(dollars(pricing.depositCents))}`,12,true);if(enabled(d,'notes')&&d.notes)para(d.notes);for(const x of d.terms||[])if(x.text)para(x.text);para(dt(d,'Thank you for your business!'));finish();}
 const enc=new TextEncoder(),parts=[],offsets=[0];let pos=0;function add(x){if(typeof x==='string')x=enc.encode(x);parts.push(x);pos+=x.length}function obj(n,body,bytes){offsets[n]=pos;add(n+' 0 obj\n'+body);if(bytes){add('\nstream\n');add(bytes);add('\nendstream')}add('\nendobj\n')}
 add('%PDF-1.4\n');obj(1,'<< /Type /Catalog /Pages 2 0 R >>');obj(2,`<< /Type /Pages /Count ${pages.length} /Kids [${pages.map((_,i)=>`${3+i*3} 0 R`).join(' ')}] >>`);pages.forEach((jpg,i)=>{const n=3+i*3;obj(n,`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /XObject << /Im0 ${n+1} 0 R >> >> /Contents ${n+2} 0 R >>`);obj(n+1,`<< /Type /XObject /Subtype /Image /Width ${W*S} /Height ${H*S} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpg.length} >>`,jpg);const c=enc.encode('q 612 0 0 792 0 0 cm /Im0 Do Q');obj(n+2,`<< /Length ${c.length} >>`,c)});const xref=pos;add(`xref\n0 ${offsets.length}\n0000000000 65535 f \n`);for(let i=1;i<offsets.length;i++)add(String(offsets[i]).padStart(10,'0')+' 00000 n \n');add(`trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`);return new File(parts,`${kind==='CHANGE ORDER'?'Change-Order':kind==='CONTRACT'?'Contract':kind==='ESTIMATE'?'Estimate':'Invoice'}-${String(d.client||'Client').replace(/[^\p{L}\p{N}-]+/gu,'-')}-${String(d.id||'draft').replace(/[^a-zA-Z0-9-]/g,'')}.pdf`,{type:'application/pdf'})
}
function downloadPDF(file){const a=document.createElement('a');a.href=URL.createObjectURL(file);a.download=file.name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000)}
async function pdfAction(d,kind,pricing=null,reportError=true){try{let image=null;const logo=company(d).logo;if(logo){image=new Image();image.src=logo;await image.decode()}return makePDF(d,kind,image,pricing)}catch(e){console.error(e);if(reportError)alert(t('Could not create PDF.'));return null}}
function bindPreviewPdf(documentData,kind,pricing=null){
 const share=$('shareEstimate'), download=$('downloadEstimate'), status=$('shareStatus');
 const messages={
  en:['Preparing PDF…','Could not create the PDF. Reopen the preview to try again.','Sharing did not open. Use Download PDF and attach the file.'],
  es:['Preparando PDF…','No se pudo crear el PDF. Vuelva a abrir la vista previa para intentarlo de nuevo.','No se abrió la hoja de compartir. Descargue el PDF y adjunte el archivo.'],
  ru:['Подготавливаем PDF…','Не удалось создать PDF. Откройте предпросмотр заново.','Меню отправки не открылось. Скачайте PDF и прикрепите файл.']
 }[lang];
 status.setAttribute('role','status');
 share.disabled=download.disabled=true;
 status.textContent=messages[0];
 setTimeout(async()=>{
  if(!download.isConnected)return;
  const file=await pdfAction(documentData,kind,pricing,false);
  if(!download.isConnected)return;
  if(!file){
   status.textContent=messages[1];
   return;
  }
  status.textContent='';
  download.disabled=share.disabled=false;
  download.onclick=()=>downloadPDF(file);
  share.onclick=async()=>{
   status.textContent='';
   const payload={files:[file]};
   try{
    if(navigator.share&&navigator.canShare?.(payload)){
     share.disabled=true;
     await navigator.share(payload);
     return;
    }
    downloadPDF(file);
    status.textContent=t('PDF downloaded. Attach it to Mail or Messages.');
   }catch(error){
    if(error.name!=='AbortError')status.textContent=messages[2];
   }finally{
    share.disabled=false;
   }
  };
 },0);
}
async function shareDocument(d,kind,pricing=null){const file=await pdfAction(d,kind,pricing);if(!file)return;try{if(navigator.share&&navigator.canShare&&navigator.canShare({files:[file]})){await navigator.share({files:[file]});return}}catch(e){if(e.name==='AbortError')return}downloadPDF(file);const status=$('shareStatus');if(status)status.textContent=t('PDF downloaded. Attach it to Mail or Messages.')}

Object.assign(dict,{'New invoice':'Новый счёт','Invoice editor':'Редактор счёта','Invoice number':'Номер счёта','Linked estimate':'Связанная смета','Standalone':'Без сметы','Payment type':'Тип платежа','Deposit':'Предоплата','Progress Payment':'Промежуточный платёж','Final Payment':'Финальный платёж','Full Payment':'Полная оплата','Custom Amount':'Произвольная сумма','Issue date':'Дата выставления','Due date':'Срок оплаты','Amount due':'К оплате','Estimate total':'Сумма сметы','Available to invoice on this estimate':'Доступно к выставлению по этой смете','Project total':'Стоимость проекта','Received':'Получено','Outstanding':'Остаток по проекту','Not yet invoiced':'Ещё не выставлено','Save invoice':'Сохранить счёт','Record payment':'Добавить оплату','Payment history':'История оплат','Payment method':'Способ оплаты','Partially Paid':'Частично оплачен','Overdue':'Просрочен','Payment amount':'Сумма платежа','Payment date':'Дата платежа','Invalid amount or date':'Некорректная сумма или дата','Amount exceeds available project balance':'Сумма превышает доступный остаток по проекту','Amount cannot be less than received payments':'Сумма не может быть меньше полученных платежей','Legacy invoice':'Старый счёт','Payment instructions (English)':'Инструкции по оплате (английский)','Choose client':'Выбрать клиента','Mark sent':'Отметить отправленным','No payments yet':'Платежей пока нет','Remaining balance':'Остаток по счёту','Invoice description (English)':'Описание счёта (английский)','Previous payments':'Предыдущие платежи','Cash':'Наличные','Check':'Чек','Credit Card':'Карта','Other':'Другое'});
let invoiceDraft=null, editingInvoiceBase=null;
const cents=v=>Math.round(Number(v)*100), dollars=v=>v/100, today=()=>{const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')};
function invoiceAmount(d){return d.schema===2?cents(d.amount):cents(sum(d))}
function paymentList(d){return d.schema===2?(d.payments||[]):d.status==='Paid'?[{amount:dollars(invoiceAmount(d)),date:'',method:'Legacy'}]:[]}
let dashboardMonthKey, dashboardRefreshFailed=false;
function refreshDashboardData(){
 try{
  const state=api('GET');
  if(!state.data)throw Error('Workspace unavailable');
  db=state.data;revision=state.revision;dashboardRefreshFailed=false;
 }catch{dashboardRefreshFailed=true;}
}
function cashChartDate(value){
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;
 const date=new Date(value+'T00:00:00Z');
 return !isNaN(date.getTime())&&date.toISOString().slice(0,10)===value;
}
function dashboardCashChart() {
 const copy={
  en:{title:'Cash flow',period:'Last six months through today',received:'Payments received',spent:'Client & project expenses',business:'Business expenses',net:'Receipts less expenses',undated:'Entries without a valid date are excluded.',other:'Expenses outside the displayed period',future:'Expenses dated after today',missing:'Expenses without a valid date',refresh:'Could not refresh data. Displayed amounts may be outdated.',retry:'Retry'},
  es:{title:'Flujo de caja',period:'Últimos seis meses hasta hoy',received:'Pagos recibidos',spent:'Clientes y proyectos',business:'Gastos de empresa',net:'Cobros menos gastos',undated:'Se excluyen los registros sin fecha válida.',other:'Gastos fuera del período mostrado',future:'Gastos con fecha posterior a hoy',missing:'Gastos sin fecha válida',refresh:'No se pudieron actualizar los datos. Los importes pueden estar desactualizados.',retry:'Reintentar'},
  ru:{title:'Движение денег',period:'Последние шесть месяцев по сегодня',received:'Поступления',spent:'Клиенты и проекты',business:'Расходы компании',net:'Поступления минус расходы',undated:'Записи без корректной даты в график не входят.',other:'Расходы за пределами шести месяцев',future:'Расходы с будущей датой',missing:'Расходы без корректной даты',refresh:'Не удалось обновить данные. Показанные суммы могут быть неактуальны.',retry:'Повторить'}
 }[lang];
 const now=new Date();
 const asOf=today();
 const shortMonth=new Intl.DateTimeFormat(lang,{month:'short'});
 const fullMonth=new Intl.DateTimeFormat(lang,{month:'long',year:'numeric'});
 const axisMoney=new Intl.NumberFormat('en-US',{notation:'compact',style:'currency',currency:'USD'});
 const months=new Map();
 for(let offset=5;offset>=0;offset--){
  const date=new Date(now.getFullYear(),now.getMonth()-offset,1);
  const key=date.getFullYear()+'-'+String(date.getMonth()+1).padStart(2,'0');
  months.set(key,{key,label:shortMonth.format(date),fullLabel:fullMonth.format(date),received:0,spent:0,business:0});
 }
 let hasUndated=false;
 const excludedExpenses={other:0,future:0,missing:0};
 function record(entry,series) {
  const amount=series==='business'?entry.amountCents:cents(entry.amount);
  if(!Number.isSafeInteger(amount)||amount<=0)return;
  if(!cashChartDate(entry.date)){
   hasUndated=true;
   if(series!=='received')excludedExpenses.missing+=amount;
   return;
  }
  const month=months.get(entry.date.slice(0,7));
  if(entry.date>asOf){if(series!=='received')excludedExpenses.future+=amount;return;}
  if(!month){if(series!=='received')excludedExpenses.other+=amount;return;}
  month[series]+=amount;
 }
 for(const invoice of db.invoices){
  for(const payment of paymentList(invoice))if(!payment.voidedAt)record(payment,'received');
 }
 for(const client of db.clients){
  for(const expense of client.expenses||[])record(expense,'spent');
 }

 for(const expense of db.businessExpenses||[])record(expense,'business');
 const values=[...months.values()];
 const selected=months.get(dashboardMonthKey)||values.at(-1);
 const max=Math.max(100,...values.map(({received,spent,business})=>Math.max(received,spent,business)));
 const magnitude=10**Math.floor(Math.log10(max/4));
 const step=Math.ceil(max/4/magnitude)*magnitude;
 const ceiling=step*4;
 const points=series=>values.map((month,i)=>[(i+.5)*100/values.length,100-month[series]*100/ceiling]);
 const receivedPoints=points('received');
 const spentPoints=points('spent');
 const wire=points=>points.map(point=>point.join(',')).join(' ');
 const dots=points=>points.map(([x,y])=>`<span style="left:${x}%;top:${y}%"></span>`).join('');
 const amount=(month,key)=>usd(dollars(month[key]));
 const difference=month=>usd(dollars(month.received-month.spent-month.business));
 return `<section class="panel dashboard-cash" aria-labelledby="dashboard-cash-title">
  <h2 id="dashboard-cash-title">${copy.title}</h2>
  <p class="muted">${copy.period}</p>
  ${dashboardRefreshFailed?`<p role="status" class="status-reminder">${copy.refresh} <button class="secondary" onclick="go('Dashboard')">${copy.retry}</button></p>`:''}
  <div class="dashboard-cash-legend">
   <span class="cash-received">${copy.received}</span><span class="cash-spent">${copy.spent}</span><span class="cash-business">${copy.business}</span>
  </div>
  <div class="dashboard-cash-chart">
   <div class="dashboard-cash-scale" aria-hidden="true">${[4,3,2,1,0].map(n=>`<span>${esc(axisMoney.format(dollars(step*n)))}</span>`).join('')}</div>
   <div class="dashboard-cash-plot" aria-hidden="true" style="--cash-selected:${receivedPoints[values.indexOf(selected)][0]}%">
    <svg viewBox="0 0 100 100" preserveAspectRatio="none">
     <polyline class="cash-received" points="${wire(receivedPoints)}" vector-effect="non-scaling-stroke"></polyline>
     <polyline class="cash-spent" points="${wire(spentPoints)}" vector-effect="non-scaling-stroke"></polyline>
     <polyline class="cash-business" points="${wire(points('business'))}" vector-effect="non-scaling-stroke"></polyline>
    </svg>
    <div class="dashboard-cash-points cash-received">${dots(receivedPoints)}</div>
    <div class="dashboard-cash-points cash-business">${dots(points('business'))}</div>
    <div class="dashboard-cash-points cash-spent">${dots(spentPoints)}</div>
   </div>
   <div class="dashboard-cash-months">${values.map((month,i)=>`<button type="button" class="secondary"
    aria-pressed="${month===selected}" aria-label="${esc(month.fullLabel)}"
    data-month="${month.key}" data-label="${esc(month.fullLabel)}" data-x="${receivedPoints[i][0]}"
    data-received="${esc(amount(month,'received'))}" data-spent="${esc(amount(month,'spent'))}"
    data-business="${esc(amount(month,'business'))}" data-net="${esc(difference(month))}" onclick="selectDashboardMonth(this)">${esc(month.label)}</button>`).join('')}</div>
  </div>
  <div class="dashboard-cash-summary" aria-live="polite">
   <h3 data-summary-month>${esc(selected.fullLabel)}</h3>
   <dl>
    <div><dt>${copy.received}</dt><dd data-summary-received>${esc(amount(selected,'received'))}</dd></div>
    <div><dt>${copy.spent}</dt><dd data-summary-spent>${esc(amount(selected,'spent'))}</dd></div>
    <div><dt>${copy.business}</dt><dd data-summary-business>${esc(amount(selected,'business'))}</dd></div>
    <div><dt>${copy.net}</dt><dd data-summary-net>${esc(difference(selected))}</dd></div>
   </dl>
  </div>
  ${hasUndated?`<p class="muted dashboard-cash-note">${copy.undated}</p>`:''}
  ${Object.entries(excludedExpenses).filter(([,value])=>value>0).map(([key,value])=>`<p class="muted dashboard-cash-note">${copy[key]}: <b>${esc(usd(dollars(value)))}</b></p>`).join('')}
 </section>`;
}
function selectDashboardMonth(button) {
 const chart=button.closest('.dashboard-cash');
 const {month,label,x,received,spent,business,net}=button.dataset;
 dashboardMonthKey=month;
 chart.querySelector('[aria-pressed="true"]').setAttribute('aria-pressed','false');
 button.setAttribute('aria-pressed','true');
 chart.querySelector('.dashboard-cash-plot').style.setProperty('--cash-selected',x+'%');
 chart.querySelector('[data-summary-month]').textContent=label;
 chart.querySelector('[data-summary-received]').textContent=received;
 chart.querySelector('[data-summary-spent]').textContent=spent;
 chart.querySelector('[data-summary-business]').textContent=business;
 chart.querySelector('[data-summary-net]').textContent=net;
}
function received(d){return paymentList(d).reduce((s,p)=>s+(p.voidedAt?0:cents(p.amount)),0)}
function invStatus(d){const p=received(d),a=invoiceAmount(d);if(a>0&&p>=a)return 'Paid';if(p>0)return 'Partially Paid';if(d.schema===2&&d.status!=='Draft'&&d.due&&d.due<today())return 'Overdue';if(d.schema===2&&['Paid','Partially Paid'].includes(d.status))return 'Unpaid';return d.status||'Unpaid'}
function projectStats(estimateId,exclude){const e=db.estimates.find(x=>x.id===estimateId);const list=db.invoices.filter(x=>x.estimateId!=null&&String(x.estimateId)===String(estimateId)&&x.id!==exclude);const total=e?estimatePreviewTotals(e).totalCents:0;const billed=list.reduce((s,x)=>s+invoiceAmount(x),0),paid=list.reduce((s,x)=>s+received(x),0);return {total,billed,paid,available:Math.max(0,total-billed)}}
function nextInvoiceNumber(){let n=Math.max(1,Number(db.nextInvoiceSequence)||1,...db.invoices.map(x=>/^INV-\d+$/.test(x.number||'')?Number(x.number.slice(4))+1:1));return 'INV-'+String(n).padStart(4,'0')}
function makeInvoice(){if(!storeEstimate())return;newInvoice(draft.id)}
function invoiceEstimateAllowed(estimate,project){
 if(!project)return !activeClient||belongs(estimate,activeClient);
 if(!belongs(estimate,project.clientId))return false;
 if(estimate.projectId)return estimate.projectId===project.id;
 return !db.invoices.some(invoice=>invoice.estimateId!=null&&String(invoice.estimateId)===String(estimate.id)&&
  invoice.projectId&&invoice.projectId!==project.id);
}
let invoiceChosenProject='';
function newInvoice(eid='',changeId=''){
 invoiceChosenProject='';editingInvoiceBase=null;
 const project=projects().find(row=>row.id===activeProject);
 const client=db.clients.find(row=>row.id===(project?.clientId||activeClient));
 invoiceDraft={schema:2,id:crypto.randomUUID(),number:nextInvoiceNumber(),estimateId:'',
  clientId:client?.id||'',client:client?.name||'',address:project?.address||client?.address||'',
  projectId:project?.id||'',project:project?.name||'',documentLanguage:client?.language||company().documentLanguage,
  type:'Custom Amount',amount:0,issue:today(),due:today(),status:'',instructions:'Due upon receipt.',description:'',payments:[]};
 if(changeId&&!linkInvoiceChange(changeId,false))return;
 if(eid&&!linkInvoice(eid,false))return;
 go('InvoiceEditor');
}
function linkInvoice(eid,draw=true){
 const d=invoiceDraft;
 const project=projects().find(row=>row.id===(activeProject||invoiceChosenProject));
 const estimate=eid!==''&&db.estimates.find(row=>String(row.id)===String(eid));
 if(eid!==''&&(!estimate||!invoiceEstimateAllowed(estimate,project))){
  alert(t('Choose an estimate for this project.'));
  if(draw)invoiceEditor();
  return false;
 }
 if(estimate){
  const client=clientFor(estimate);
  Object.assign(d,{estimateId:estimate.id,changeOrderId:'',projectId:project?.id||estimate.projectId||'',
   clientId:client?.id||'',client:estimate.client,
   address:project?.address||estimate.address,project:project?.name||estimate.project,
   documentLanguage:client?.language||company().documentLanguage});
  setPaymentType('Deposit',false);
 }else if(d.estimateId||d.changeOrderId){
  const client=db.clients.find(row=>row.id===(project?.clientId||activeClient));
  Object.assign(d,{estimateId:'',changeOrderId:'',projectId:project?.id||'',project:project?.name||'',
   clientId:client?.id||'',client:client?.name||'',address:project?.address||client?.address||'',
   documentLanguage:client?.language||company().documentLanguage,
   amount:0,description:'',type:'Custom Amount'});
 }
 if(draw)invoiceEditor();
 return true;
}
function invoiceChangeOptions(scope,currentId=''){
 return projects().filter(p=>projectOwner(p)&&(scope?p.id===scope.id:!activeClient||p.clientId===activeClient))
  .flatMap(p=>changeOrders(p).filter(o=>o.id===currentId||(o.status==='Approved'&&changeOrderAvailable(o.id)>0)).map(order=>({p,order})));
}
function linkInvoiceChange(cid,draw=true){
 const d=invoiceDraft,scope=projects().find(p=>p.id===(activeProject||invoiceChosenProject));
 const item=invoiceChangeOptions(scope).find(x=>x.order.id===cid);
 if(!item){alert(t('Choose an approved change order with an available balance.'));if(draw)invoiceEditor();return false}
 const {p,order:o}=item,client=projectOwner(p);
 if(!client)return false;
 Object.assign(d,{estimateId:'',changeOrderId:o.id,projectId:p.id,clientId:p.clientId,
  client:o.client||client.name,address:o.address||p.address||client.address||'',project:p.name,
  description:o.number+' — '+o.description,amount:dollars(changeOrderAvailable(cid,d.id)),
  documentLanguage:o.documentLanguage||client.language||company().documentLanguage,type:'Custom Amount'});
 if(draw)invoiceEditor();
 return true;
}
function selectInvoiceSource(value){
 if(value.startsWith('change:'))return linkInvoiceChange(value.slice(7));
 return linkInvoice(value.startsWith('estimate:')?value.slice(9):'');
}
function invoiceSourceSelect(d,scope,locked){
 const estimates=db.estimates.filter(e=>e.id===d.estimateId||invoiceEstimateAllowed(e,scope));
 const changes=invoiceChangeOptions(scope,d.changeOrderId);
 const current=d.changeOrderId?changeOrderById(d.changeOrderId):null;
 if(current&&!changes.some(x=>x.order.id===d.changeOrderId))changes.push(current);
 return `<label for="invoiceSource">${t('Invoice source')}</label><select id="invoiceSource" ${locked?'disabled':''} onchange="selectInvoiceSource(this.value)">
 <option value="">${t('Standalone')}</option>
 ${estimates.length?`<optgroup label="${esc(t('Estimates'))}">${estimates.map(e=>`<option value="estimate:${esc(e.id)}" ${d.estimateId===e.id?'selected':''}>${esc(e.client+' — '+e.project)} (${usd(dollars(projectStats(e.id,d.id).available))})</option>`).join('')}</optgroup>`:''}
 ${changes.length?`<optgroup label="${esc(t('Change Orders'))}">${changes.map(({p,order:o})=>`<option value="change:${esc(o.id)}" ${d.changeOrderId===o.id?'selected':''}>${esc((projectOwner(p)?.name||'')+' — '+p.name+' — '+o.number+' — '+o.description)} (${usd(dollars(changeOrderAvailable(o.id,d.id)))})</option>`).join('')}</optgroup>`:''}</select>`;
}
Object.assign(dict,{'Invoice source':'Основание для счёта','Choose an approved change order with an available balance.':'Выберите согласованные дополнительные работы с доступным остатком.','Available to invoice on this change order':'Доступно к выставлению по дополнительным работам'});
Object.assign(spanish,{'Invoice source':'Origen de la factura','Choose an approved change order with an available balance.':'Seleccione una orden de cambio aprobada con saldo disponible.','Available to invoice on this change order':'Disponible para facturar en esta orden de cambio'});
Object.assign(dict,{'Choose an estimate for this project.':'Выберите смету для этого проекта.'});
Object.assign(spanish,{'Choose an estimate for this project.':'Seleccione un presupuesto para este proyecto.'});
function setPaymentType(type,draw=true){let d=invoiceDraft;d.type=type;const e=db.estimates.find(x=>x.id===d.estimateId);if(e){const s=projectStats(e.id,d.id);if(type==='Deposit')d.amount=dollars(Math.min(s.available,estimatePreviewTotals(e).depositCents));if(['Final Payment','Full Payment'].includes(type))d.amount=dollars(s.available)}if(d.changeOrderId){if(['Final Payment','Full Payment'].includes(type))d.amount=dollars(changeOrderAvailable(d.changeOrderId,d.id));}else d.description=type==='Custom Amount'?'':type;if(draw)invoiceEditor()}
function invoiceEditorDraft(invoice){
 const d=structuredClone(invoice);
 if(d.schema===2)return d;
 return {...d,schema:2,number:d.number||nextInvoiceNumber(),estimateId:d.estimateId??'',
  type:d.type||'Full Payment',amount:dollars(invoiceAmount(d)),issue:d.issue||'',due:d.due||'',
  status:d.status==='Paid'?'Sent':d.status,description:d.description??'Original invoice',
  instructions:d.instructions??d.notes??'',payments:paymentList(d),clientId:d.clientId??clientFor(d)?.id??''};
}
function editInvoice(i){
 invoiceChosenProject='';
 const d=db.invoices.find(x=>x.id===i);if(!d)return;
 editingInvoiceBase=d.schema===2?structuredClone(d):null;
 invoiceDraft=invoiceEditorDraft(d);go('InvoiceEditor');
}
function invField(k,label,type='text',disabled=false){return `<div><label>${t(label)}</label><input ${disabled?'disabled':''} type="${type}" ${type==='number'?'min="0" step=".01"':''} value="${esc(invoiceDraft[k])}" oninput="invoiceDraft['${k}']=this.value;refreshInvoiceTotals()"></div>`}
function selectInvoiceProject(pid){
 invoiceChosenProject=pid;
 const d=invoiceDraft,p=projects().find(x=>x.id===pid&&x.clientId===d.clientId);
 if(pid&&!p)return;
 Object.assign(d,{projectId:p?.id||'',project:p?.name||'',address:p?.address||db.clients.find(c=>c.id===d.clientId)?.address||'',estimateId:'',changeOrderId:'',amount:0,type:'Custom Amount',description:''});
 invoiceEditor();
}
function newInvoiceProjectPicker(d,locked){
 if(activeProject||locked||!d.clientId)return '';
 const options=projects().filter(p=>p.clientId===d.clientId);
 if(!options.length)return '';
 return `<label>${t('Project')}<select onchange="selectInvoiceProject(this.value)"><option value="">${t('No project')}</option>${options.map(p=>`<option value="${esc(p.id)}" ${p.id===d.projectId?'selected':''}>${esc(p.name)}</option>`).join('')}</select></label>`;
}
function invoiceEditor(){
 const d=invoiceDraft;
 const savedInvoice=db.invoices.find(invoice=>invoice.id===d.id);
 const locked=d.payments.length>0||savedInvoice?.schema===2||!!(savedInvoice&&d.changeOrderId);
 const scope=projects().find(row=>row.id===(activeProject||invoiceChosenProject));
 $('app').innerHTML=`<div class="top"><h1>${t('Invoice editor')}</h1><button class="secondary" onclick="returnClient('Invoices')">${t('Back')}</button></div><div class="panel document-editor-panel">${newInvoiceProjectPicker(d,locked)}${invoiceSourceSelect(d,scope,locked)}${!d.estimateId&&!d.changeOrderId?`<label>${t('Choose client')}</label><select onchange="const c=db.clients.find(x=>x.id===this.value);if(c){if(invoiceDraft.clientId!==c.id){invoiceChosenProject='';invoiceDraft.projectId='';invoiceDraft.project='';}invoiceDraft.clientId=c.id;invoiceDraft.client=c.name;invoiceDraft.address=c.address;invoiceDraft.documentLanguage=c.language||company().documentLanguage;invoiceEditor()}"><option value="">${t('Select client')}</option>${db.clients.filter(c=>!activeClient||c.id===activeClient).map(c=>`<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select>`:''}<div class="grid">${d.changeOrderId?`<p>${t('Linked change order')}: ${esc(changeOrderById(d.changeOrderId)?.order.number||'')}</p>`:''}${invField('client','Client name','text',!!(d.estimateId||d.changeOrderId))}${invField('address','Property address','text',!!(d.estimateId||d.changeOrderId))}${invField('project','Project name','text',!!(d.projectId||d.estimateId||d.changeOrderId))}${invField('number','Invoice number','text',true)}${invField('issue','Issue date','date')}${invField('due','Due date','date')}</div></div><div class="panel document-editor-panel"><label>${t('Payment type')}</label><select onchange="setPaymentType(this.value)">${['Deposit','Progress Payment','Final Payment','Full Payment','Custom Amount'].map(x=>`<option ${d.type===x?'selected':''} value="${x}">${t(x)}</option>`).join('')}</select><div class="grid">${invField('amount','Amount','number')}${invField('description','Invoice description (English)')}</div><label>${t('Payment instructions (English)')}</label><textarea oninput="invoiceDraft.instructions=this.value">${esc(d.instructions)}</textarea>${statusField('invoice','invoiceEditorStatus',d.status,'invoiceDraft.status=this.value;',invStatus(d))}<div id="invoiceTotals"></div><div class="form-actions"><button onclick="storeInvoice()">${t('Save invoice')}</button><button class="secondary" onclick="if(validateInvoice())invoicePreview(invoiceDraft,true)">${t('Preview / PDF')}</button>${savedInvoice?deleteButton('invoice',savedInvoice.id):''}</div></div>`;refreshInvoiceTotals()}
function invoiceSummary(d){
 const projectId=projectOf(d);
 const project=projects().find(p=>p.id===projectId && belongs(d,p.clientId));
 if(project){
  const docs=projectDocs(project);
  const totals=projectNumbers(project,docs);
  const current=docs.ins.find(invoice=>invoice.id===d.id);
  return {label:'Project total',total:totals.budget,paid:totals.paid,
          previousPaid:totals.paid-(current?received(current):0),unbilled:totals.unbilled,available:Math.max(0,totals.budget-totals.billed+(current&&!['Draft','Cancelled','Void'].includes(current.status)?invoiceAmount(current):0))};
 }
 if(!d.estimateId || !db.estimates.some(e=>e.id===d.estimateId))return null;
 const estimate=projectStats(d.estimateId);
 const current=db.invoices.find(invoice=>invoice.id===d.id && invoice.estimateId===d.estimateId);
 return {label:'Estimate total',total:estimate.total,paid:estimate.paid,
         previousPaid:estimate.paid-(current?received(current):0)};
}
function refreshInvoiceTotals(){
 const el=$('invoiceTotals');if(!el)return;
 const d=invoiceDraft,s=invoiceSummary(d);
 updateStatusReminder('invoice','invoiceEditorStatus',d.status?invStatus(d):'');
 const limit=d.estimateId?projectStats(d.estimateId,d.id):null;
 const changeLimit=d.changeOrderId?changeOrderAvailable(d.changeOrderId,d.id):null;
 el.innerHTML=`${s?`<p>${t(s.label)}: ${usd(dollars(s.total))} · ${t('Previous payments')}: ${usd(dollars(s.previousPaid))} · ${t('Remaining contract amount')}: ${usd(dollars(Math.max(0,s.total-s.paid)))}</p>`:''}
  ${s?.unbilled!=null?`<p>${t('Remaining to invoice')}: ${usd(dollars(s.unbilled))}</p>`:''}
  ${limit?`<p>${t('Available to invoice on this estimate')}: ${usd(dollars(limit.available))}</p>`:''}
  ${changeLimit!==null?`<p>${t('Available to invoice on this change order')}: ${usd(dollars(changeLimit))}</p>`:''}
  <p class="total">${t('Amount due')}: ${usd(dollars(invoiceAmount(d)-received(d)))}</p>`;
}
function reconcileInvoiceEditor(state){
 const live=state.data?.invoices.find(i=>i.id===editingInvoiceBase.id);
 if(!live)return false;
 const confirmedPayment=editingInvoiceBase.status==='Draft'&&live.status==='Sent'&&
  live.payments?.length>(editingInvoiceBase.payments?.length||0);
 const comparable=({payments,...rest})=>JSON.stringify({...rest,status:confirmedPayment?'Sent':rest.status});
 if(comparable(live)!==comparable(editingInvoiceBase))return false;
 if(confirmedPayment){
  if(invoiceDraft.status!=='Draft'&&invoiceDraft.status!=='Sent')return false;
  invoiceDraft.status='Sent';
  const select=$('invoiceEditorStatus');if(select){select.value='Sent';updateStatusReminder('invoice','invoiceEditorStatus','Sent');}
 }
 editingInvoiceBase=structuredClone(live);
 db=state.data;revision=state.revision;
 invoiceDraft.payments=structuredClone(live.payments||[]);
 refreshInvoiceTotals();
 return true;
}
function validateInvoice(){const d=invoiceDraft,a=invoiceAmount(d);if(!requireStatus('invoice',d.status,'invoiceEditorStatus'))return false;if(!d.client.trim()||!d.project.trim()){alert(t('Enter client and project'));return false}if(!Number.isSafeInteger(a)||a<=0||!d.issue||!d.due||d.due<d.issue){alert(t('Invalid amount or date'));return false}if(a<received(d)){alert(t('Amount cannot be less than received payments'));return false}if(d.changeOrderId){const x=changeOrderById(d.changeOrderId);if(!x||x.p.id!==d.projectId||x.p.clientId!==d.clientId||d.estimateId||a>changeOrderAvailable(d.changeOrderId,d.id)){alert(t('Amount exceeds available project balance'));return false}}if(d.estimateId&&a>projectStats(d.estimateId,d.id).available){alert(t('Amount exceeds available project balance'));return false}const totals=invoiceSummary(d),old=db.invoices.find(i=>i.id===d.id);if(d.status!=='Draft'&&totals?.total>0&&totals.available!=null&&(!old||old.status==='Draft'||a>invoiceAmount(old))&&a>totals.available){alert(t('Amount exceeds available project balance'));return false}return true}
let pendingNewInvoice=null;
function issueNewInvoice(d) {
  const source=d.changeOrderId?
    '/projects/'+encodeURIComponent(d.projectId)+'/change-orders/'+encodeURIComponent(d.changeOrderId):
    d.estimateId?(d.projectId?'/projects/'+encodeURIComponent(d.projectId):'')+
      '/estimates/'+encodeURIComponent(d.estimateId):'';
  const fields={revision,amountCents:invoiceAmount(d),issue:d.issue,due:d.due,type:d.type,
    status:d.status,description:d.description||'',instructions:d.instructions||'',documentLanguage:d.documentLanguage};
  if(!source)Object.assign(fields,{client:d.client,project:d.project,address:d.address||'',clientId:d.clientId??'',projectId:d.projectId??''});
  let attempt=pendingNewInvoice?.id===d.id?pendingNewInvoice:
    {id:d.id,source,fields};
  const request=new XMLHttpRequest();
  try {
    if(attempt.source!==source || JSON.stringify(attempt.fields)!==JSON.stringify(fields)){
      const state=api('GET');
      if(state.data?.invoices.some(invoice=>invoice.id===d.id)){
        db=state.data;revision=state.revision;pendingNewInvoice=null;returnClient('Invoices');return;
      }
      attempt={id:d.id,source,fields};
    }
    pendingNewInvoice=attempt;
    request.open('PUT','/api/v1'+attempt.source+'/invoices/'+encodeURIComponent(attempt.id),false);
    request.setRequestHeader('Content-Type','application/json');
    request.setRequestHeader('X-FoxFix','local');
    request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
    request.send(JSON.stringify(attempt.fields));
    if(request.status===401){location.replace('/');return;}
    if(request.status===409||request.status===422){
      pendingNewInvoice=null;
      const state=api('GET');db=state.data;revision=state.revision;
    }
    if(request.status!==201)throw Error(String(request.status));
    const state=api('GET');db=state.data;revision=state.revision;
    pendingNewInvoice=null;
    returnClient('Invoices');
  } catch(error) {
    alert(({en:'Invoice not confirmed. Review the invoice and try saving again.',ru:'Выставление счёта не подтверждено. Проверьте счёт и повторите сохранение.',es:'Factura sin confirmar. Revise la factura y vuelva a guardarla.'})[lang]);
  }
}
function reviewInvoiceChanges(state,live){
 const labels={client:'Client name',address:'Property address',project:'Project name',description:'Invoice description (English)',
  instructions:'Payment instructions (English)',amount:'Amount',type:'Payment type',issue:'Issue date',due:'Due date',
  status:'Status',documentLanguage:'Document language',clientId:'Client'};
 const words={
  en:['Invoice changed on another device','Review changes','Your draft','Saved version','Review the selected values before saving.'],
  es:['Factura modificada en otro dispositivo','Revisar cambios','Su borrador','Versión guardada','Revise los valores seleccionados antes de guardar.'],
  ru:['Счёт изменён на другом устройстве','Проверить изменения','Ваш черновик','Сохранённая версия','Проверьте выбранные значения перед сохранением.']
 }[lang];
 const merged=structuredClone(live),conflicts=[];
 for(const key of Object.keys(labels)){
  const base=editingInvoiceBase[key],local=invoiceDraft[key],saved=live[key];
  if(local===base||local===saved)continue;
  if(saved===base)merged[key]=local;
  else conflicts.push(key);
 }
 const choices=conflicts.map(key=>`<label for="resolve-${key}">${esc(t(labels[key]))}</label><select id="resolve-${key}">
  <option value="saved">${esc(words[3])} — ${esc(live[key]??'')}</option>
  <option value="local">${esc(words[2])} — ${esc(invoiceDraft[key]??'')}</option></select>`).join('');
 foxDialog(words[0],`<p>${esc(words[4])}</p>${choices}`,words[1],()=>{
  for(const key of conflicts)if($('resolve-'+key).value==='local')merged[key]=invoiceDraft[key];
  db=state.data;revision=state.revision;editingInvoiceBase=structuredClone(live);
  invoiceDraft=merged;invoiceEditor();return true;
 });
}
function recoverDeletedInvoice(state){
 const words={
  en:['Invoice deleted on another device','Keep your entries in a new draft? It will receive a new number when you save it.','Create new draft'],
  es:['Factura eliminada en otro dispositivo','¿Conservar sus datos en un nuevo borrador? Se asignará un número nuevo al guardar.','Crear borrador'],
  ru:['Счёт удалён на другом устройстве','Перенести введённые данные в новый черновик? При сохранении он получит новый номер.','Создать черновик']
 }[lang];
 foxDialog(words[0],`<p>${esc(words[1])}</p>`,words[2],()=>{
  db=state.data;revision=state.revision;
  invoiceDraft={...invoiceDraft,id:crypto.randomUUID(),number:nextInvoiceNumber(),status:'Draft',payments:[]};
  editingInvoiceBase=null;
  invoiceEditor();return true;
 });
}
function saveInvoiceFields(d,changed){
 const terms=changed.some(k=>k!=='description'&&k!=='instructions');
 const fields={revision,description:d.description||'',instructions:d.instructions||''};
 if(terms)Object.assign(fields,{amountCents:invoiceAmount(d),issue:d.issue,due:d.due});
 for(const key of ['status','type','documentLanguage','client','project','address','clientId']){
  if(changed.includes(key))fields[key]=d[key];
 }
 const request=new XMLHttpRequest();
 try{
  request.open('PATCH','/api/v1/invoices/'+encodeURIComponent(d.id)+(terms?'/terms':'/notes'),false);
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.setRequestHeader('X-FoxFix','local');
  request.setRequestHeader('Content-Type','application/json');
  request.send(JSON.stringify(fields));
  if(request.status===401){location.replace('/');return}
  if(request.status!==200)throw Error();
  const state=api('GET');db=state.data;revision=state.revision;
  editingInvoiceBase=null;returnClient('Invoices');
 }catch{
  alert(({en:'Save not confirmed. Review the invoice and retry.',ru:'Сохранение не подтверждено. Проверьте счёт и повторите попытку.',es:'Guardado sin confirmar. Revise la factura y vuelva a intentarlo.'})[lang]);
 }
}
function storeInvoice(){
 if(editingInvoiceBase){
  let ready=false,state;
  try{state=api('GET');ready=reconcileInvoiceEditor(state)}catch{}
  const live=state?.data?.invoices.find(i=>i.id===editingInvoiceBase.id);
  if(!ready&&live){reviewInvoiceChanges(state,live);return}
  if(state?.data && !live){recoverDeletedInvoice(state);return}
  if(!ready){
   alert(({en:'Could not confirm the current invoice. Reopen it before saving.',es:'No se pudo confirmar la factura actual. Vuelva a abrirla antes de guardar.',ru:'Не удалось подтвердить текущую версию счёта. Откройте его заново перед сохранением.'})[lang]);
   return;
  }
 }
 if(!validateInvoice())return;
 if(editingInvoiceBase){
  const changed=Object.keys(invoiceDraft).filter(k=>JSON.stringify(invoiceDraft[k])!==JSON.stringify(editingInvoiceBase[k]));
  if(changed.length)saveInvoiceFields(invoiceDraft,changed);
  else returnClient('Invoices');
  return;
 }
 const d=structuredClone(invoiceDraft);d.companySnapshot ||= structuredClone(company());d.documentLanguage ||= db.clients.find(c=>c.id===d.clientId)?.language||company().documentLanguage;if(activeClient)d.clientId=activeClient;d.amount=dollars(invoiceAmount(d));let i=db.invoices.findIndex(x=>x.id===d.id);if(i<0)return issueNewInvoice(d);if(d.projectId&&!projects().some(p=>p.id===d.projectId&&p.clientId===d.clientId))d.projectId='';const updated={...db,invoices:db.invoices.map((row,index)=>index===i?d:row),
 nextInvoiceSequence:Math.max(Number(db.nextInvoiceSequence)||1,Number((d.number||'').replace(/^INV-/,''))+1||1)};
 try{revision=api('PUT',{revision,data:updated}).revision}catch(error){alert(error.message);return}
 db=updated;editingInvoiceBase=null;returnClient('Invoices')}
function invoicesPage(){const a=$('app');a.innerHTML=`<div class="top"><h1>${t('Invoices')}</h1><button onclick="newInvoice()">+ ${t('New invoice')}</button></div><div class="grid">${[['Amount',db.invoices.reduce((s,d)=>s+invoiceAmount(d),0)],['Received',db.invoices.reduce((s,d)=>s+received(d),0)],['Unpaid issued invoices',db.invoices.filter(d=>d.status!=='Draft').reduce((s,d)=>s+Math.max(0,invoiceAmount(d)-received(d)),0)],['Draft',db.invoices.filter(d=>d.status==='Draft').reduce((s,d)=>s+invoiceAmount(d),0)]].map(([k,v])=>`<div class="panel"><div class="muted">${t(k)}</div><div class="metric">${usd(dollars(v))}</div></div>`).join('')}</div><div class="panel scroll">${invoiceRecordTable(db.invoices.filter(d=>!activeClient||belongs(d,activeClient)),true)}</div>`}
function paymentPage(i){const d=db.invoices[i];if(!d||d.schema!==2)return;const s=invoiceSummary(d);$('app').innerHTML=`<div class="top"><h1>${t('Payment history')} — ${esc(d.number)}</h1><button class="secondary" onclick="returnClient('Invoices')">${t('Back')}</button></div><div class="panel"><h3>${esc(d.client)} · ${esc(d.project)}</h3>${s?`<p>${t(s.label)}: ${usd(dollars(s.total))} · ${t('Received')}: ${usd(dollars(s.paid))} · ${t('Outstanding')}: ${usd(dollars(Math.max(0,s.total-s.paid)))}</p>`:''}<p>${t('Amount due')}: <b>${usd(dollars(invoiceAmount(d)-received(d)))}</b></p>${recordTable(['Payment date','Payment method','Amount'],paymentList(d).map((payment,index)=>({
 values:[esc(payment.date||'—'),esc(t(payment.method)),usd(payment.amount)],
 actions:payment.voidedAt?`<span class="muted">${t('Payment voided')}</span>`
  :`<button type="button" class="secondary" onclick="confirmVoidPayment(${i},${index})">${t('Void payment')}</button>`
})))}${invoiceAmount(d)>received(d)?`<div class="grid"><div><label>${t('Payment amount')}</label><input id="payAmount" type="number" min="0.01" step=".01" value="${dollars(invoiceAmount(d)-received(d))}"></div><div><label>${t('Payment date')}</label><input id="payDate" type="date" value="${today()}"></div><div><label>${t('Payment method')}</label><select id="payMethod">${['Cash','Check','Zelle','ACH','Credit Card','Other'].map(k=>`<option value="${k}">${t(k)}</option>`).join('')}</select></div></div><p><button onclick="recordPayment(${i})">${t('Record payment')}</button></p>`:''}</div>`;restorePaymentForm(d)}
Object.assign(dict,{'Void payment':'Отменить оплату','Void payment?':'Отменить оплату?','Payment voided':'Оплата отменена','The payment will remain in history. The amount due will be recalculated.':'Запись останется в истории. Сумма к оплате будет пересчитана.'});
Object.assign(spanish,{'Void payment':'Anular pago','Void payment?':'¿Anular el pago?','Payment voided':'Pago anulado','The payment will remain in history. The amount due will be recalculated.':'El pago quedará en el historial y se recalculará el saldo pendiente.'});
function confirmVoidPayment(invoiceIndex,paymentIndex){
 const invoice=db.invoices[invoiceIndex];
 const payment=invoice?.payments?.[paymentIndex];
 if(!payment||payment.voidedAt)return;
 const expected=revision;
 foxDialog('Void payment?',`<p><strong>${usd(payment.amount)}</strong> · ${esc(payment.date||'—')}</p>
  <p>${t('The payment will remain in history. The amount due will be recalculated.')}</p>`,'Void payment',()=>{
   const path='invoices/'+encodeURIComponent(invoice.id)+'/payments/'+paymentIndex+'/void';
   if(!writeResource('POST',path,{},expected))return false;
   const index=db.invoices.findIndex(row=>row.id===invoice.id);
   if(index>=0)paymentPage(index);
   else returnClient('Invoices');
   return true;
  },true);
}
function paymentStorageKey(invoice){
  return JSON.stringify(['pendingPayment',ownerProfile.email,ownerProfile.companyId,invoice.id]);
}
function restorePaymentForm(invoice){
  const key=paymentStorageKey(invoice);
  const attempt=JSON.parse(sessionStorage.getItem(key));
  if(!attempt)return;
  if(invoice.payments?.some(p=>p.id===attempt.id)){sessionStorage.removeItem(key);return;}
  if($('payAmount')){
    $('payAmount').value=dollars(attempt.body.amountCents);
    $('payDate').value=attempt.body.date;
    $('payMethod').value=attempt.body.method;
  }
}
function recordPayment(i){
  const invoice=db.invoices[i],field=$('payAmount');
  const amount=cents(field.value),date=$('payDate').value,method=$('payMethod').value;
  if(!field.checkValidity()||!Number.isSafeInteger(amount)||amount<=0||amount>invoiceAmount(invoice)-received(invoice)||!date){
    alert(t('Invalid amount or date'));return;
  }
  const key=paymentStorageKey(invoice);
  const attempt=JSON.parse(sessionStorage.getItem(key))||
    {id:crypto.randomUUID(),body:{amountCents:amount,date,method,revision}};
  if(attempt.body.amountCents!==amount||attempt.body.date!==date||attempt.body.method!==method){
    restorePaymentForm(invoice);
    alert(({en:'Review the pending payment before retrying.',es:'Revise el pago pendiente antes de reintentarlo.',ru:'Проверьте данные предыдущего платежа перед повторной отправкой.'})[lang]);
    return;
  }
  sessionStorage.setItem(key,JSON.stringify(attempt));
  const request=new XMLHttpRequest();
  try{
    request.open('PUT','/api/v1/invoices/'+encodeURIComponent(invoice.id)+'/payments/'+attempt.id,false);
    request.setRequestHeader('Content-Type','application/json');
    request.setRequestHeader('X-FoxFix','local');
    request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
    request.send(JSON.stringify(attempt.body));
    if(request.status===401){location.replace('/');return;}
    if(request.status===409||request.status===422)sessionStorage.removeItem(key);
    if(request.status!==200)throw Error(String(request.status));
    const state=api('GET');
    db=state.data;revision=state.revision;
    sessionStorage.removeItem(key);
    const index=db.invoices.findIndex(d=>d.id===invoice.id);
    if(index>=0){if(projectQuickContext?.pid===activeProject)returnClient('Invoices');else paymentPage(index)}else go('Invoices');
  }catch(error){
    const messages={en:'Payment not confirmed. Refresh the page and check the balance before retrying.',
      es:'Pago sin confirmar. Actualice la página y revise el saldo antes de reintentarlo.',
      ru:'Платёж не подтверждён. Обновите страницу и проверьте остаток перед повтором.'};
    alert(messages[lang]+' ('+(request.status||'network')+')');
  }
}
function invoicePDFData(d,s=invoiceSummary(d)){const a=invoiceAmount(d),p=received(d);return {companySnapshot:d.companySnapshot,documentLanguage:d.documentLanguage,id:d.number||d.id,client:d.client,address:d.address,project:d.project,items:[{name:d.description||d.type||'Payment',qty:1,unit:'payment',rate:dollars(a)},...(p?[{name:dt(d,'Payments received on this invoice'),qty:1,unit:'payment',rate:-dollars(p)}]:[])],hiddenFields:['materials','markup','discount','deposit'],notes:[`${dt(d,"Invoice")}: ${d.number||d.id}`,`${dt(d,"Issue date")}: ${d.issue||''}`,`${dt(d,"Due date")}: ${d.due||''}`,s?`${dt(d,s.label)}: ${usd(dollars(s.total))}\n${dt(d,"Previous payments on other invoices")}: ${usd(dollars(s.previousPaid))}`:'',d.instructions||''].filter(Boolean).join('\n'),terms:[],charges:[],invoiceMeta:true}}
function previewInvoiceSummary(d,editing){
 const pid=projectOf(d);
 if(!pid||!projects().some(p=>p.id===pid&&belongs(d,p.clientId)))return {invoice:d,summary:invoiceSummary(d)};
 const originalRevision=revision;
 const totals=loadProjectFinancials(pid);
 if(!totals)return null;
 const stored=db.invoices.find(invoice=>invoice.id===d.id);
 if((editing && revision!==originalRevision)||(!editing && !stored))return null;
 const invoice=editing?d:stored;
 if(projectOf(invoice)!==pid)return null;
 return {invoice,summary:{label:'Project total',total:totals.budgetCents,paid:totals.receivedCents,
  previousPaid:totals.receivedCents-(stored?received(stored):0)}};
}
function invoicePreview(d,editing=false){if(d.schema!==2){preview(d,'INVOICE');return}let previewData;
 try{previewData=previewInvoiceSummary(d,editing)}catch{previewData=null}
 if(!previewData){alert(({en:'Reopen the invoice to refresh its financial summary.',ru:'Откройте счёт заново, чтобы обновить финансовую сводку.',es:'Vuelva a abrir la factura para actualizar su resumen financiero.'})[lang]);return}
 d=previewData.invoice;const s=previewData.summary,a=invoiceAmount(d),p=received(d);const pd=invoicePDFData(d,s);$('app').innerHTML=`<div class="row noprint"><button class="secondary" onclick="${editing?'invoiceEditor()':'returnClient(\'Invoices\')'}">${t('Back')}</button><button class="desktop-print" onclick="window.print()">${t('Print / Save as PDF')}</button><button id="shareEstimate">${t('Share PDF')}</button><button id="downloadEstimate">${t('Download PDF')}</button>${invoicePreviewDeleteAction(d.id)}<span id="shareStatus"></span></div>${statusReminderHTML('invoice',invStatus(d))}<div class="panel"><div class="top"><div>${companyHeader(d)}</div><div><h2>${dt(d,"INVOICE")}</h2><p>${esc(d.number)}<br>${dt(d,"Issued")}: ${esc(d.issue)}<br>${dt(d,"Due")}: ${esc(d.due)}</p></div></div><hr><p>${dt(d,"Bill to")}: <b>${esc(d.client)}</b><br>${esc(d.address)}</p><h2>${esc(d.project)}</h2>${s?`<p>${dt(d,s.label)}: ${usd(dollars(s.total))}<br>${dt(d,"Previous payments on other invoices")}: ${usd(dollars(s.previousPaid))}</p>`:''}<table><tr><th>${dt(d,"Description")}</th><th>${dt(d,"Amount")}</th></tr><tr><td>${esc(d.description||d.type)}</td><td>${usd(dollars(a))}</td></tr><tr><td>${dt(d,"Payments received on this invoice")}</td><td>${usd(dollars(p))}</td></tr></table><p class="total">${dt(d,"AMOUNT DUE")}: ${usd(dollars(a-p))}</p><p style="white-space:pre-wrap">${esc(d.instructions)}</p><p>${dt(d,"Thank you for your business!")}</p></div>`;bindPreviewPdf(pd,'INVOICE')}


Object.assign(dict,{'Open client':'Открыть карточку','General information':'Основная информация','Back to clients':'К списку клиентов','Accepted estimates':'Принятые сметы','All active quotes':'Все действующие сметы','Actual material expenses':'Фактические расходы на материалы','Received payments':'Получено от клиента','Remaining on accepted estimates':'Остаток по принятым сметам','Received less materials':'Получено за вычетом материалов','Material expense log':'Учёт расходов на материалы','Add expense':'Добавить расход','Expense description':'Описание расхода','Date':'Дата','No records':'Нет записей','Not yet accepted':'Не принятые сметы не считаются задолженностью.','Financial note':'Получено за вычетом материалов — не чистая прибыль: труд, накладные расходы и налоги не вычтены.','Unlinked payments':'Платежи без привязки к смете или проекту','Estimate balance':'Остаток по смете','Remove expense?':'Удалить расход?','Invalid expense':'Проверьте дату и сумму расхода','Edit information':'Редактировать данные','Unassigned documents':'Документы без клиента','Client documents':'Документы клиента','Billed':'Выставлено','Quoted estimates':'Сумма смет','Estimated material costs':'Плановые затраты на материалы','Save expense':'Сохранить расход'});
let activeClient=null,clientTab='Expenses';
function clientFor(d){if(d.clientId)return db.clients.find(c=>c.id===d.clientId);if(d.estimateId){const e=db.estimates.find(x=>x.id===d.estimateId);if(e)return clientFor(e)}const matches=db.clients.filter(c=>c.name.trim().toLowerCase()===String(d.client||'').trim().toLowerCase());const exact=matches.filter(c=>String(c.address||'').trim().toLowerCase()===String(d.address||'').trim().toLowerCase());return exact.length===1?exact[0]:matches.length===1?matches[0]:null}
function belongs(d,cid){return clientFor(d)?.id===cid}

function openClientAt(i){const c=db.clients[i];if(!c)return;activeClient=c.id;clientTab='Expenses';go('ClientCard');window.scrollTo(0,0)}
function returnClient(tab){if(activeProject&&projects().some(p=>p.id===activeProject)){projectTab=tab;go('ProjectCard');return;}if(activeClient&&db.clients.some(c=>c.id===activeClient)){clientTab=tab;go('ClientCard');window.scrollTo(0,0)}else go(tab)}
const expenseCategories = {
 materials:'Materials', labor:'Labor / helpers', subcontractors:'Subcontractors',
 rental:'Equipment rental', disposal:'Disposal', delivery:'Delivery', permits:'Permits',
 transport:'Transport', other:'Other'
};
Object.assign(dict, {
 'Materials':'Материалы','Description (optional)':'Описание (необязательно)','Remaining contract amount':'Остаток по договору','Unpaid issued invoices':'Долг по выставленным счетам',
 'Remaining to invoice':'Осталось выставить','Expenses':'Расходы','Category':'Категория','Labor / helpers':'Рабочие и помощники',
 'Subcontractors':'Субподрядчики','Equipment rental':'Аренда оборудования','Disposal':'Утилизация',
 'Delivery':'Доставка','Permits':'Разрешения','Transport':'Транспорт','Other':'Прочее',
 'Edit expense':'Изменить расход','Actual expenses':'Фактические расходы',
 'Receipts less expenses':'Поступления за вычетом расходов',
 'Budget less recorded expenses':'Бюджет за вычетом учтённых расходов',
 'Only recorded expenses are included.':'В расчёт входят только внесённые расходы.'
});
Object.assign(spanish, {
 'Materials':'Materiales','Description (optional)':'Descripción (opcional)','Remaining contract amount':'Saldo pendiente del contrato','Unpaid issued invoices':'Saldo de facturas emitidas',
 'Remaining to invoice':'Pendiente de facturar','Expenses':'Gastos','Category':'Categoría','Labor / helpers':'Mano de obra y ayudantes',
 'Subcontractors':'Subcontratistas','Equipment rental':'Alquiler de equipo','Disposal':'Eliminación de residuos',
 'Delivery':'Entrega','Permits':'Permisos','Transport':'Transporte','Other':'Otros',
 'Edit expense':'Editar gasto','Actual expenses':'Gastos reales',
 'Receipts less expenses':'Cobros menos gastos','Budget less recorded expenses':'Presupuesto menos gastos registrados',
 'Only recorded expenses are included.':'Solo se incluyen los gastos registrados.'
});
function expenseFields(client, expense = {}, prefix = 'expense') {
 const options = Object.entries(expenseCategories).map(([key,label]) =>
  `<option value="${key}" ${key===(expense.category||'materials')?'selected':''}>${t(label)}</option>`).join('');
 return `<div class="grid expense-fields">
  <div><label for="${prefix}Date">${t('Date')}</label><input type="date" id="${prefix}Date" data-expense-field="Date" value="${esc(expense.date??today())}"></div>
  <div><label for="${prefix}Category">${t('Category')}</label><select id="${prefix}Category" data-expense-field="Category">${options}</select></div>
  <div><label for="${prefix}Project">${t('Project')}</label><select id="${prefix}Project" data-expense-field="Project">${projectSelect(client.id,expense.projectId||'')}</select></div>
  <div><label for="${prefix}Description">${t('Description (optional)')}</label><input id="${prefix}Description" data-expense-field="Description" value="${esc(expense.description??'')}"></div>
  <div><label for="${prefix}Amount">${t('Amount')} ($)</label><input id="${prefix}Amount" data-expense-field="Amount" type="number" min=".01" step=".01" value="${esc(expense.amount??'')}"></div>
 </div>`;
}
function storeExpense(client, root, old, expected=revision) {
 const field = key => root.querySelector('[data-expense-field="'+key+'"]').value;
 const amount = Number(field('Amount')), description = field('Description').trim(), date = field('Date');
 if(!date || !root.querySelector('[data-expense-field="Amount"]').validity.valid ||
    !Number.isSafeInteger(cents(amount)) || cents(amount)<=0) {
  alert(t('Invalid expense')); return false;
 }
 return writeResource('PUT','expenses/'+encodeURIComponent(old?.id||crypto.randomUUID()),{
  clientId:String(client.id),description,date,amountCents:cents(amount),category:field('Category'),projectId:field('Project')||null
 },expected);
}
function addExpense(){
 const client=db.clients.find(c=>c.id===activeClient);
 if(storeExpense(client,$('clientTabBody'))) clientCard();
}
function expenseDialog(expenseId) {
 const expected=revision;
 const client=db.clients.find(c=>c.id===activeClient);
 const old=client.expenses?.find(x=>x.id===expenseId);
 if(expenseId && !old)return;
 foxDialog(old?'Edit expense':'Add expense',expenseFields(client,old||{projectId:activeProject},'dialogExpense'),'Save changes',()=>{
  if(!storeExpense(client,$('foxDialog'),old,expected))return false;
  if(page==='Expenses')businessLedger.render();else if(activeProject)projectCard();else clientCard();
  return true;
 });
}
function removeExpense(expenseId){
 const expected=revision;
 const client = db.clients.find(c=>c.id===activeClient);
 const expense = client?.expenses?.find(x=>x.id===expenseId);
 if(!expense)return;
 const category = t(expenseCategories[expense.category||'materials']);
 const details = [expense.date, expense.description].filter(Boolean).map(esc).join(' · ');
 const body = `<p><strong>${esc(usd(expense.amount))} · ${esc(category)}</strong></p>${details?`<p>${details}</p>`:''}`;
 foxDialog('Remove expense?',body,'Delete',()=>{
  if(!writeResource('DELETE','expenses/'+encodeURIComponent(expenseId),{},expected))return false;
  if(page==='Expenses')businessLedger.render();else if(activeProject)projectCard();else clientCard();
  return true;
 },true);
}
function recordTable(headers, records, tableClass=''){
 return `<div class="scroll"><table class="record-table ${tableClass}" role="table">
  <thead role="rowgroup"><tr role="row">${headers.map(k=>`<th role="columnheader" scope="col">${t(k)}</th>`).join('')}<th role="columnheader" scope="col"></th></tr></thead>
  <tbody role="rowgroup">${records.map(({values,actions})=>`<tr role="row">
   ${values.map((value,index)=>`<td role="cell"><span class="record-label" aria-hidden="true">${t(headers[index])}</span><span class="record-value">${value}</span></td>`).join('')}
   <td role="cell"><div class="record-actions">${actions}</div></td></tr>`).join('')||
    `<tr role="row"><td role="cell" colspan="${headers.length+1}">${t('No records')}</td></tr>`}
  </tbody></table></div>`;
}
const receiptWords={en:['Receipt','Attach receipt','Download receipt','Remove receipt','PDF, JPG or PNG — up to 5 MB.','Receipt operation failed. Check the file and refresh.'],ru:['Чек','Прикрепить чек','Скачать чек','Удалить чек','PDF, JPG или PNG — до 5 МБ.','Не удалось выполнить действие с чеком. Проверьте файл и обновите страницу.'],es:['Recibo','Adjuntar recibo','Descargar recibo','Eliminar recibo','PDF, JPG o PNG — hasta 5 MB.','No se pudo completar la operación. Revise el archivo y recargue.']};
async function expenseReceiptDialog(eid){
 const w=receiptWords[lang],cid=ownerProfile.companyId,expected=revision,url='/api/v1/expenses/'+encodeURIComponent(eid)+'/receipt';
 const headers={'X-FoxFix':'local','X-Company-Id':cid};
 try{
  const head=await fetch(url,{method:'HEAD',headers});
  if(ownerProfile.companyId!==cid||revision!==expected)return;
  if(head.status!==200&&head.status!==404)throw Error();
  const has=head.ok;
  const dlg=foxDialog(w[0],has?`<p>${esc(w[0])}</p><button id="downloadReceipt" class="secondary">${esc(w[2])}</button>`:`<label for="receiptFile">${esc(w[4])}</label><input id="receiptFile" type="file" accept="application/pdf,image/png,image/jpeg" required><p id="receiptError" role="alert"></p>`,has?w[3]:w[1],()=>{
   if(has&&!confirm(w[3]+'?'))return false;
   const file=has?null:$('receiptFile').files[0];
   if(!has&&(!file||file.size>5*1024*1024||!['application/pdf','image/png','image/jpeg'].includes(file.type))){$('receiptError').textContent=w[4];return false;}
   const button=$('foxConfirm');button.disabled=true;
   fetch(url+'?revision='+expected,{method:has?'DELETE':'PUT',headers:has?headers:{...headers,'Content-Type':file.type},body:has?undefined:file}).then(r=>{if(!r.ok)throw Error();if(dlg.open)dlg.close();}).catch(()=>{button.disabled=false;alert(w[5]);});
   return false;
  },has);
  if(has)$('downloadReceipt').onclick=async()=>{try{const r=await fetch(url,{headers});if(!r.ok)throw Error();const b=await r.blob(),ext={'application/pdf':'pdf','image/png':'png','image/jpeg':'jpg'}[b.type];downloadPDF(new File([b],'receipt.'+ext,{type:b.type}));}catch{alert(w[5]);}};
 }catch{alert(w[5]);}
}
function expenseTable(expenses){
 const headers=['Date','Category','Description','Project','Amount'];
 return recordTable(headers,expenses.map(x=>({
  values:[esc(x.date),t(expenseCategories[x.category||'materials']),esc(x.description||'—'),
   esc(projects().find(p=>p.id===x.projectId)?.name||t('No project')),usd(x.amount)],
  actions:`<button class="secondary" data-id="${esc(x.id)}" onclick="expenseReceiptDialog(this.dataset.id)">${esc(receiptWords[lang][0])}</button> <button class="secondary" data-id="${esc(x.id)}" onclick="expenseDialog(this.dataset.id)">${t('Edit')}</button>
   <button class="danger delete-control" aria-label="${esc(t('Delete'))}" data-id="${esc(x.id)}" onclick="removeExpense(this.dataset.id)">${deleteControlContent(t('Delete'))}</button>`
 })));
}
function estimateStatusHTML(status){const cls=status==='Accepted'?'invoice-paid':status==='Declined'?'':'invoice-unpaid';return `<span class="${cls}">${esc(status?t(status):statusWords().choose)}</span>${statusReminderHTML('estimate',status)}`;}
function estimateListTable(){
 const headers=['Project','Client','Status','Total'];
 return recordTable(headers,db.estimates.map((estimate,index)=>({
  values:[esc(estimate.project),esc(estimate.client),estimateStatusHTML(estimate.status),usd(sum(estimate))],
  actions:`<button class="secondary" onclick="edit(db.estimates[${index}].id)">${t('Open')}</button>
    ${deleteButton('estimate',estimate.id)} <button class="secondary" data-id="${esc(estimate.id)}" onclick="newContract(this.dataset.id)">${t('Create contract')}</button>`
 })));
}
function estimateRecordTable(estimates, extraActions=()=>''){
 const headers=['Project','Status','Total','Received','Estimate balance'];
 return recordTable(headers,estimates.map(e=>{
  const stats=projectStats(e.id);
  return {
   values:[esc(e.project),estimateStatusHTML(e.status),usd(sum(e)),usd(dollars(stats.paid)),usd(dollars(Math.max(0,stats.total-stats.paid)))],
   actions:`<button onclick="edit('${esc(e.id)}')">${t('Open')}</button>
    <button class="secondary" onclick="newInvoice('${esc(e.id)}')">${t('Create invoice')}</button>
    <button class="secondary" data-id="${esc(e.id)}" onclick="newContract(this.dataset.id)">${t('Create contract')}</button>
    ${deleteButton('estimate',e.id)}${extraActions(e)}`
  };
 }));
}
function invoiceRecordTable(invoices,showClient=false,extraActions=()=>''){
 const headers=['Invoice number',...(showClient?['Client']:[]),'Project','Amount','Received','Amount due',
  ...(showClient?['Due date']:[]),'Status'];
 return recordTable(headers,invoices.map(invoice=>{
  const index=db.invoices.indexOf(invoice);
  const amount=invoiceAmount(invoice), paid=received(invoice);
  return {
   values:[esc(invoice.number||t('Legacy invoice')),...(showClient?[esc(invoice.client)]:[]),
    esc(invoice.project),usd(dollars(amount)),usd(dollars(paid)),usd(dollars(amount-paid)),
    ...(showClient?[esc(invoice.due||'—')]:[]),
    `<span class="${invoiceStatusClass(invoice)}">${esc(t(invStatus(invoice)))}</span>${statusReminderHTML('invoice',invStatus(invoice))}`],
   actions:`<button onclick="invoicePreview(db.invoices[${index}])">${t('View')}</button>
    <button class="secondary" onclick="editInvoice(db.invoices[${index}].id)">${t('Edit')}</button>
    ${invoice.schema===2?`<button class="secondary" onclick="paymentPage(${index})">${t('Payment history')}</button>`:''}
    ${deleteButton('invoice',invoice.id)}${extraActions(invoice)}`
  };
 }));
}
function clientCard(){const c=db.clients.find(x=>x.id===activeClient);if(!c){go('Clients');return}const es=db.estimates.filter(x=>belongs(x,c.id)),ins=db.invoices.filter(x=>belongs(x,c.id)),accepted=es.filter(e=>e.status==='Accepted'),contract=accepted.filter(e=>!projectOf(e)).reduce((a,e)=>a+cents(sum(e)),0)+projects().filter(p=>p.clientId===c.id).reduce((a,p)=>a+projectNumbers(p).budget,0),paid=ins.reduce((a,d)=>a+received(d),0),spent=(c.expenses||[]).reduce((a,x)=>a+cents(x.amount),0),remaining=accepted.filter(e=>!projectOf(e)).reduce((a,e)=>a+Math.max(0,cents(sum(e))-ins.filter(d=>d.estimateId===e.id).reduce((b,d)=>b+received(d),0)),0)+projects().filter(p=>p.clientId===c.id).reduce((a,p)=>a+projectNumbers(p).remaining,0),unlinked=ins.filter(d=>!d.estimateId&&!projectOf(d)).reduce((a,d)=>a+received(d),0);const metric=(k,v)=>`<div class="panel metriccard"><div class="muted">${t(k)}</div><div class="metric">${usd(dollars(v))}</div></div>`;
$('app').innerHTML=`<div class="top noprint"><button class="secondary" onclick="go('Clients')">← ${t('Back to clients')}</button><div class="client-card-actions"><button class="secondary" type="button" onclick="editCardInfo()">${t('Edit information')}</button><button type="button" class="secondary client-delete-button" data-id="${esc(c.id)}" onclick="requestDeleteClient(this.dataset.id)">${esc(t('Delete client'))}</button></div></div><h1 style="margin-top:20px">${esc(c.name)}</h1><div class="muted client-card-contact">${[c.phone,c.email,c.address].filter(Boolean).map(value=>`<span>${esc(value)}</span>`).join('')}</div><div class="grid clientmetrics">${metric('Project budget',contract)}${metric('Received payments',paid)}${metric('Actual expenses',spent)}${metric('Receipts less expenses',paid-spent)}${metric('Project remaining',remaining)}</div><p class="muted">${t('Only recorded expenses are included.')} ${t('Not yet accepted')} ${t('Unlinked payments')}: ${usd(dollars(unlinked))}</p>${statusAttentionSummary({estimates:es,invoices:ins,contracts:contracts().filter(d=>d.clientId===c.id),projects:projects().filter(p=>p.clientId===c.id),changes:projects().filter(p=>p.clientId===c.id).flatMap(changeOrders)},false)}<div class="clienttabs noprint">${['Expenses','Estimates','Invoices','Contracts','Projects'].map(k=>`<button class="${clientTab===k?'':'secondary'}" onclick="clientTab='${k}';clientCard()">${t(k)}${k==='Estimates'?' ('+es.length+')':k==='Invoices'?' ('+ins.length+')':k==='Contracts'?' ('+contracts().filter(d=>d.clientId===c.id).length+')':''}</button>`).join('')}</div><div id="clientTabBody"></div>`;
const body=$('clientTabBody');if(clientTab==='Expenses'){body.innerHTML=`<div class="panel"><h3>${t('Expenses')}</h3>${expenseFields(c)}<p><button onclick="addExpense()">+ ${t('Add expense')}</button></p>${expenseTable(c.expenses||[])}</div>`}else if(clientTab==='Estimates'){body.innerHTML=`<div class="panel scroll"><div class="top"><h3>${t('Estimates')}</h3><button onclick="newEstimate()">${t('+ New estimate')}</button></div>${estimateRecordTable(es)}</div>`}else if(clientTab==='Projects'){body.innerHTML=projectList(c.id)}else if(clientTab==='Contracts'){body.innerHTML=contractsList(c)}else{body.innerHTML=`<div class="panel scroll"><div class="top"><h3>${t('Invoices')}</h3><button onclick="newInvoice()">+ ${t('New invoice')}</button></div>${invoiceRecordTable(ins)}</div>`}}
function editCardInfo(){
 const client=db.clients.find(c=>c.id===activeClient);
 if(client)clientFormDialog(client,()=>clientCard());
}

Object.assign(dict,{'Delete':'Удалить','Delete estimate?':'Удалить смету?','Delete invoice?':'Удалить счёт?','This action cannot be undone.':'Это действие нельзя отменить.','This estimate has linked invoices. Remove or resolve those invoices first.':'К этой смете привязаны счета. Сначала разберитесь с этими счетами.','Deleting this invoice also removes its recorded payments and changes client balances.':'Удаление счёта также удалит записанные платежи и изменит баланс клиента.','Edit material expense':'Редактирование расходов на материалы','OK':'ОК','Confirm deletion':'Подтвердить удаление'});
function invoiceStatusClass(d){const status=invStatus(d);return status==='Paid'?'invoice-paid':status==='Draft'?'invoice-draft':status==='Partially Paid'?'invoice-partial':'invoice-unpaid'}
function hasReceipt(d){return !!d && (d.payments?.some(payment=>!payment.voidedAt) || (d.schema!==2 && d.status==='Paid'))}
function deleteButton(kind,recordId,label='Delete'){if(kind==='invoice'&&hasReceipt(db.invoices.find(d=>d.id===recordId)))return '';return `<button type="button" class="danger delete-control" aria-label="${esc(t(label))}" data-record="${esc(recordId)}" onclick="requestDelete('${kind}',this.dataset.record)">${deleteControlContent(t(label))}</button>`}
Object.assign(dict,{'Delete invoice':'Удалить счёт','Invoice has recorded payments':'По счёту есть оплаты. Удаление недоступно.'});
Object.assign(spanish,{'Delete invoice':'Eliminar factura','Invoice has recorded payments':'La factura tiene pagos registrados y no se puede eliminar.'});
function invoicePreviewDeleteAction(id){
 const saved=db.invoices.find(invoice=>invoice.id===id);
 if(!saved)return '';
 if(hasReceipt(saved))return `<span class="muted invoice-delete-note">${t('Invoice has recorded payments')}</span>`;
 return deleteButton('invoice',id,'Delete invoice');
}
function foxDialog(title,body,action,callback,danger=false,{focusTitle=false,form}={}){const old=$('foxDialog');if(old)old.remove();const dlg=document.createElement('dialog');dlg.id='foxDialog';dlg.className='fox-dialog';dlg.setAttribute('aria-labelledby','foxDialogTitle');dlg.innerHTML=`<h2 id="foxDialogTitle"${focusTitle?' tabindex="-1" autofocus':''}>${esc(t(title))}</h2>${body}<div class="row form-actions"><button type="button" class="secondary" id="foxCancel">${t('Cancel')}</button><button type="${form?'submit':'button'}"${form?` form="${esc(form)}"`:''} class="${danger?'danger':''}" id="foxConfirm">${esc(t(action))}</button></div>`;document.body.appendChild(dlg);dlg.addEventListener('close',()=>dlg.remove(),{once:true});$('foxCancel').onclick=()=>dlg.close();if(!form)$('foxConfirm').onclick=()=>{if(callback()!==false)dlg.close()};dlg.showModal();return dlg}
function requestDelete(kind,recordId){
 if(kind==='estimate'){
  const matches=db.estimates.filter(e=>String(e.id)===String(recordId));
  if(matches.length!==1)return;
  const estimate=matches[0],expectedRevision=revision;
  const linked=row=>row.estimateId!=null && String(row.estimateId)===String(estimate.id);
  if(db.invoices.some(linked)||contracts().some(linked)){
   const reason=db.invoices.some(linked)?'This estimate has linked invoices. Remove or resolve those invoices first.':'Project has linked records';
   foxDialog('Delete estimate?',`<p>${esc(t(reason))}</p>`,'OK',()=>true);return;
  }
  foxDialog('Delete estimate?',`<p><b>${esc(estimate.project)}</b><br>${esc(estimate.client)}</p><p>${esc(t('This action cannot be undone.'))}</p>`,
   'Confirm deletion',()=>deleteFinancialDocument('estimates',estimate.id,expectedRevision),true);
  return;
 }
 const matches=db.invoices.filter(row=>String(row.id)===String(recordId));
 if(matches.length!==1)return;
 const invoice=matches[0],expectedRevision=revision;
 if(hasReceipt(invoice)){alert(historyMessage('payment_history'));return}
 foxDialog('Delete invoice?',`<p><b>${esc(invoice.number||invoice.project||invoice.id)}</b><br>${esc(invoice.client)}</p><p>${esc(t('This action cannot be undone.'))}</p>`,
  'Confirm deletion',()=>deleteFinancialDocument('invoices',invoice.id,expectedRevision),true);
}
function deleteFinancialDocument(collection,id,expectedRevision){
 const request=new XMLHttpRequest();
 try{
  request.open('DELETE','/api/v1/'+collection+'/'+encodeURIComponent(id)+'?revision='+expectedRevision,false);
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.setRequestHeader('X-FoxFix','local');
  request.send();
  if(request.status===401){location.replace('/');return}
  if(request.status!==200)throw Error();
  const result=JSON.parse(request.responseText);
  revision=result.revision;
  if(collection==='invoices'){
   db.nextInvoiceSequence=result.nextInvoiceSequence;
   const invoice=db.invoices.find(row=>row.id===id);
   if(invoice?.payments?.length)(db.archivedInvoices||=[]).push(invoice);
  }
  db[collection]=db[collection].filter(row=>row.id!==id);
  if(collection==='invoices' && page==='InvoiceEditor'){
   returnClient('Invoices');
   return;
  }
 }catch{
  alert((collection==='invoices'?{en:'Deletion not confirmed. Review the invoice and its payments.',ru:'Удаление не подтверждено. Проверьте счёт и его оплаты.',es:'Eliminación sin confirmar. Revise la factura y sus pagos.'}:{en:'Deletion not confirmed. Review the estimate and its linked documents.',ru:'Удаление не подтверждено. Проверьте смету и связанные документы.',es:'Eliminación sin confirmar. Revise el presupuesto y sus documentos vinculados.'})[lang]);
  const state=api('GET');db=state.data;revision=state.revision;
 }
 render();
}


Object.assign(dict,{'Contracts':'Договоры','Create contract':'Создать договор','Contract editor':'Редактор договора','Contract number':'Номер договора','Choose estimate':'Выберите смету','Start date':'Начало работ','Completion date':'Окончание работ','Contractor address':'Адрес подрядчика','Contractor phone':'Телефон подрядчика','Insurance details':'Страхование','Scope of work':'Перечень работ','Payment schedule':'График платежей','Warranty':'Гарантия','Permits':'Разрешения','Subcontractors':'Субподрядчики','Additional conditions':'Дополнительные условия','Save contract':'Сохранить договор','Signed':'Подписан','Cancelled':'Отменён','Awaiting Signature':'Ожидает подписи','Mark as Signed':'Отметить подписанным','Duplicate':'Дублировать','Delete contract?':'Удалить договор?','Contract template':'Шаблон договора','Review draft before use. Legal review and complete cancellation forms are required.':'Проверьте черновик. Перед использованием необходима юридическая проверка и заполненные формы отмены.','Contract details are saved independently of the estimate.':'Данные договора сохраняются независимо от сметы.','Signed contracts are locked.':'Подписанные договоры заблокированы.','Fill required fields before marking signed.':'Заполните обязательные поля перед отметкой о подписании.','Confirm signed copy exists?':'Подтвердите наличие подписанного экземпляра.','Special order materials':'Материалы под специальный заказ','Deposit amount':'Сумма депозита','Contract date':'Дата договора','Save template':'Сохранить шаблон'});
let contractDraft=null,contractBaseRevision=null;
const contracts=()=>db.contracts||(db.contracts=[]);
const contractDefaults={contractorAddress:'',contractorPhone:'',insurance:'',warranty:'',permits:'Contractor will arrange required permits; owner will pay permit fees unless otherwise stated.',subcontractors:'',conditions:'Changes to scope, price or schedule require written approval by both parties before additional work begins.'};
function contractTemplate(){const expected=revision;let d={...contractDefaults,...db.contractTemplate};$('app').innerHTML=`<h1>${t('Contract template')}</h1><div class="panel">${contractInputs(d,true)}<button id="saveTemplate">${t('Save template')}</button></div>`;document.querySelectorAll('[data-contract-field]').forEach(el=>el.oninput=()=>d[el.dataset.contractField]=el.value);$('saveTemplate').onclick=()=>{const fields=Object.fromEntries(templateFields.map(([key])=>[key,d[key]]));if(writeResource('PUT','settings/contract-template',fields,expected))go('Contracts')}}
const templateFields=[['contractorAddress','Contractor address'],['contractorPhone','Contractor phone'],['insurance','Insurance details'],['warranty','Warranty'],['permits','Permits'],['subcontractors','Subcontractors'],['conditions','Additional conditions']];
function contractInputs(d,template=false){return templateFields.map(([k,l])=>`<p><label>${t(l)}</label><textarea data-contract-field="${k}" oninput="${template?'db.contractTemplate= db.contractTemplate||{};db.contractTemplate[this.dataset.contractField]=this.value':'contractDraft[this.dataset.contractField]=this.value'}">${esc(d[k])}</textarea></p>`).join('')}
function chooseContract(){const es=db.estimates.filter(e=>(!activeClient||belongs(e,activeClient))&&(!activeProject||projectOf(e)===activeProject));if(!es.length){alert(({en:'Create and save an estimate first.',ru:'Сначала создайте и сохраните смету.',es:'Primero cree y guarde un presupuesto.'})[lang]);return}foxDialog('Create contract',`<label>${t('Choose estimate')}</label><select id="contractEstimate"><option value="">—</option>${es.map(e=>`<option value="${esc(e.id)}">${esc(e.project)} — ${esc(e.client)} — ${usd(sum(e))}</option>`).join('')}</select>`,'Create contract',()=>{const e=$('contractEstimate').value;if(!e){$('contractEstimate').focus();return false}return newContract(e)!==false})}
function nextContractNumber(){return 'CTR-'+String(Math.max(1,+db.nextContractSequence||1,...contracts().map(c=>(+String(c.number).replace('CTR-','')||0)+1))).padStart(4,'0')}
function newContract(eid){
 const matches=db.estimates.filter(estimate=>String(estimate.id)===String(eid));
 if(matches.length!==1)return false;
 const e=matches[0];
 let pricing;
 try{pricing=estimatePreviewTotals(e)}catch{
  alert(({en:'Could not calculate the estimate. Check the amounts and deposit.',ru:'Не удалось рассчитать смету. Проверьте суммы и предоплату.',es:'No se pudo calcular el presupuesto. Revise los importes y el anticipo.'})[lang]);
  return false;
 }
 if(pricing.totalCents<=0){alert(t('Invalid amount or date'));return false;}
 contractBaseRevision=revision;
 const depositAmount=dollars(pricing.depositCents);
 const c=clientFor(e);if(c)activeClient=c.id;
 contractDraft={...contractDefaults,contractorAddress:company().address,contractorPhone:company().phone,
  insurance:company().insurance,...Object.fromEntries(Object.entries(db.contractTemplate||{}).filter(([k,v])=>!['contractorAddress','contractorPhone','insurance'].includes(k)||String(v||'').trim())),documentLanguage:'en',id:id(),number:nextContractNumber(),
  estimateId:e.id,projectId:e.projectId||'',clientId:c?.id||e.clientId||'',client:e.client,address:e.address||c?.address||'',
  phone:c?.phone||'',email:c?.email||'',project:e.project,estimate:structuredClone(e),
  amount:dollars(pricing.totalCents),depositAmount,specialMaterials:0,date:today(),start:'',end:'',status:'',
  scope:e.items.map(x=>`${x.name} — ${x.qty} ${x.unit}`).join('\n'),
  payment:[enabled(e,'deposit')?`Deposit: ${usd(depositAmount)}`:'',...(e.terms||[]).map(x=>x.text),e.notes||''].filter(Boolean).join('\n')};
 go('ContractEditor');
}
function editContract(cid){const c=contracts().find(x=>x.id===cid);if(!c)return;if(c.status==='Signed'||c.status==='Cancelled'){showContract(c);return}contractBaseRevision=revision;contractDraft=structuredClone(c);go('ContractEditor')}
function contractField(k,label,type='text'){return `<p><label>${t(label)}</label><input ${['client','project','amount'].includes(k)?'required':''} type="${type}" ${type==='number'?'min="0" step=".01"':''} value="${esc(contractDraft[k])}" data-k="${k}" oninput="contractDraft[this.dataset.k]=this.value"></p>`}
function contractEditor(){const d=contractDraft;if(!d){returnClient('Contracts');return}$('app').innerHTML=`<div class="top"><h1>${t('Contract editor')} — ${esc(d.number)}</h1><button class="secondary" onclick="returnClient('Contracts')">${t('Back')}</button></div><p class="muted">${t('Review draft before use. Legal review and complete cancellation forms are required.')}</p><div class="panel"><div class="grid">${contractField('client','Client')}${contractField('address','Address')}${contractField('phone','Phone')}${contractField('email','Email')}${contractField('project','Project')}${contractField('date','Contract date','date')}${contractField('start','Start date','date')}${contractField('end','Completion date','date')}${contractField('amount','Total','number')}${contractField('depositAmount','Deposit amount','number')}${contractField('specialMaterials','Special order materials','number')}</div>${[['scope','Scope of work'],['payment','Payment schedule']].map(([k,l])=>`<p><label>${t(l)}</label><textarea rows="5" data-k="${k}" oninput="contractDraft[this.dataset.k]=this.value">${esc(d[k])}</textarea></p>`).join('')}${contractInputs(d)}${statusField('contract','contractEditorStatus',d.status,'contractDraft.status=this.value;')}<p class="row"><button onclick="if(storeContract())returnClient('Contracts')">${t('Save contract')}</button><button class="secondary" onclick="if(requireStatus('contract',contractDraft.status,'contractEditorStatus'))showContract(contractDraft,true)">${t('Preview')}</button></p></div>`}
function storeContract(){if(!requireStatus('contract',contractDraft.status,'contractEditorStatus'))return false;for(const el of $('app').querySelectorAll('input[required]'))if(!el.reportValidity())return false;const d=contractDraft;d.companySnapshot ||= structuredClone(company());d.documentLanguage ||= db.clients.find(c=>c.id===d.clientId)?.language||company().documentLanguage;if(!d.client.trim()||!d.project.trim()||!Number.isFinite(+d.amount)||+d.amount<=0||!Number.isFinite(+d.depositAmount)||+d.depositAmount<0||+d.depositAmount>+d.amount||!Number.isFinite(+d.specialMaterials)||+d.specialMaterials<0){alert(t('Invalid amount or date'));return false}if(d.start&&d.end&&d.end<d.start){alert(t('Invalid amount or date'));return false}const index=contracts().findIndex(row=>row.id===d.id);
 const request=new XMLHttpRequest();
 try{
  request.open(index<0?'POST':'PUT','/api/v1/contracts'+(index<0?'':'/'+encodeURIComponent(d.id)),false);
  request.setRequestHeader('Content-Type','application/json');
  request.setRequestHeader('X-FoxFix','local');
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.send(JSON.stringify({revision:contractBaseRevision,item:d}));
  if(request.status===401){location.replace('/');return false}
  if(request.status!==200&&request.status!==201)throw Error();
  const saved=JSON.parse(request.responseText);
  if(index<0)contracts().push(saved.item);else contracts()[index]=saved.item;
  contractDraft=structuredClone(saved.item);revision=contractBaseRevision=saved.revision;
  db.nextContractSequence=saved.nextContractSequence;return true;
 }catch{
  alert(({en:'Contract not saved. Check the required fields and latest version.',ru:'Договор не сохранён. Проверьте обязательные поля и актуальность версии.',es:'Contrato sin guardar. Abra la versión actual antes de reintentar.'})[lang]+' ('+(request.status||'network')+')');
  if(request.status===409){const state=api('GET');db=state.data;revision=state.revision}
  return false;
 }
}
function contractSections(d){return [['Contract number',d.number],['Contract date',d.date],['Contractor address',d.contractorAddress],['Contractor phone',d.contractorPhone],['Customer contact',[d.phone,d.email].filter(Boolean).join(' · ')],['Approximate start and completion',`${d.start||'Not specified'} — ${d.end||'Not specified'}`],['Scope of work',d.scope],['Contract price',usd(d.amount)],['Deposit',usd(d.depositAmount)],['Special order materials',usd(d.specialMaterials)],['Payment schedule',d.payment],...templateFields.slice(2).map(([k,l])=>[l,d[k]]),['Right to cancel','The owner may cancel this agreement without penalty within three business days of signing, except where a statutory emergency exception applies. Cancellation is not limited to written notice.'],['Registration information','Pennsylvania Office of Attorney General, Bureau of Consumer Protection: 1-888-520-6680.'],['Signatures','Owner: __________________________  Date: __________\nContractor: ______________________  Date: __________']];}
function contractPDFData(d){return {companySnapshot:d.companySnapshot,documentLanguage:d.documentLanguage,id:d.number,client:d.client,address:d.address,project:d.project,items:[],hiddenFields:['materials','markup','discount','deposit','notes'],terms:[],contractMeta:{status:d.status,sections:contractSections(d)}}}
function showContract(d,editing=false){const pd=contractPDFData(d);$('app').innerHTML=`<div class="row noprint"><button class="secondary" id="contractBack">${t('Back')}</button><button id="contractDownload">${t('Download PDF')}</button><button id="contractShare">${t('Share PDF')}</button><button class="desktop-print" onclick="window.print()">${t('Print / Save as PDF')}</button><span id="shareStatus"></span></div>${statusReminderHTML('contract',d.status)}<div class="panel">${companyHeader(d)}<h2>HOME IMPROVEMENT CONTRACT</h2><p><b>${esc(d.client)}</b><br>${esc(d.address)}<br>${esc(d.project)}</p>${d.status==='Draft'?'<p><b>DRAFT — FOR REVIEW ONLY</b></p>':''}${contractSections(d).map(([k,v])=>`<h3 style="margin-top:20px;margin-bottom:5px">${esc(k)}</h3><p style="white-space:pre-wrap;overflow-wrap:anywhere">${esc(v||'Not specified')}</p>`).join('')}</div>`;$('contractBack').onclick=()=>editing?contractEditor():returnClient('Contracts');$('contractDownload').onclick=async()=>{const f=await pdfAction(pd,'CONTRACT');if(f)downloadPDF(f)};$('contractShare').onclick=()=>shareDocument(pd,'CONTRACT');if(d.status==='Signed')signedFileControls(d)}
async function signedFileControls(contract){
 const text={
  en:['Signed PDF','Select signed PDF','Attach permanently','Download signed PDF','Select a PDF up to 20 MiB.','Reload the contract and try again.','This signed copy cannot be replaced.'],
  es:['PDF firmado','Elegir PDF firmado','Adjuntar definitivamente','Descargar PDF firmado','Seleccione un PDF de hasta 20 MiB.','Vuelva a abrir el contrato e inténtelo de nuevo.','Esta copia firmada no se puede reemplazar.'],
  ru:['Подписанный PDF','Выбрать подписанный PDF','Прикрепить окончательно','Скачать подписанный PDF','Выберите PDF размером до 20 МиБ.','Откройте договор заново и повторите попытку.','После сохранения заменить подписанную копию нельзя.']
 }[lang];
 const expected=revision, url='/api/v1/contracts/'+encodeURIComponent(contract.id)+'/signed-file';
 const headers={'X-Company-Id':ownerProfile.companyId,'X-FoxFix':'local'};
 const panel=document.createElement('div');
 panel.className='panel noprint';panel.id='signedFilePanel';
 $('contractBack').parentElement.after(panel);
 panel.innerHTML='<h3>'+text[0]+'</h3><div class="form-actions"></div><p role="status"></p>';
 const actions=panel.querySelector('.form-actions'),status=panel.querySelector('[role=status]');
 function showDownload(){
  actions.replaceChildren();
  const button=document.createElement('button');button.textContent=text[3];actions.append(button);
  button.onclick=async()=>{
   button.disabled=true;status.textContent='';
   try{
    const response=await fetch(url,{headers});
    if(!response.ok)throw Error();
    const blob=await response.blob();
    if(panel.isConnected)downloadPDF(new File([blob],'signed-'+(contract.number||'contract')+'.pdf',{type:'application/pdf'}));
   }catch{status.textContent=text[5]}finally{button.disabled=false}
  };
 }
 try{
  const result=await fetch(url,{method:'HEAD',headers});
  if(!panel.isConnected)return;
  if(result.ok){showDownload();return}
  if(result.status!==404)throw Error();
  actions.innerHTML='<label>'+text[1]+'<input type="file" accept="application/pdf,.pdf"></label><button disabled>'+text[2]+'</button>';
  const input=actions.querySelector('input'),button=actions.querySelector('button');
  input.onchange=()=>{
   const file=input.files[0];
   button.disabled=!file||file.size>20*1024*1024||!file.size;
   status.textContent=!file?'':button.disabled?text[4]:text[6];
  };
  button.onclick=async()=>{
   button.disabled=true;input.disabled=true;
   try{
    const response=await fetch(url+'?revision='+expected,{method:'PUT',headers:{...headers,'Content-Type':'application/pdf'},body:input.files[0]});
    if(!response.ok)throw Error();
    status.textContent='';showDownload();
   }catch{status.textContent=text[5];input.disabled=false;button.disabled=false}
  };
 }catch{status.textContent=text[5]}
}
function recordSignedCopy(contract,expectedRevision){
 const request=new XMLHttpRequest();
 try{
  request.open('POST','/api/v1/contracts/'+encodeURIComponent(contract.id)+'/signed-copy',false);
  request.setRequestHeader('Content-Type','application/json');
  request.setRequestHeader('X-FoxFix','local');
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.send(JSON.stringify({revision:expectedRevision,date:today()}));
  if(request.status===401){location.replace('/');return false}
  if(request.status!==200)throw Error();
  const result=JSON.parse(request.responseText);
  db.contracts=contracts().map(row=>row.id===contract.id?result.item:row);
  revision=result.revision;returnClient('Contracts');return true;
 }catch{
  alert(({en:'Signature status not confirmed. Reopen the contract before retrying.',ru:'Статус подписания не подтверждён. Откройте договор заново.',es:'Estado de firma sin confirmar. Vuelva a abrir el contrato.'})[lang]);
  if(request.status===409){const state=api('GET');db=state.data;revision=state.revision;returnClient('Contracts')}
  return true;
 }
}
function deleteContract(contract,expectedRevision){
 const request=new XMLHttpRequest();
 try{
  request.open('DELETE','/api/v1/contracts/'+encodeURIComponent(contract.id)+'?revision='+expectedRevision,false);
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.setRequestHeader('X-FoxFix','local');
  request.send();
  if(request.status===401){location.replace('/');return}
  if(request.status!==200)throw Error();
  const result=JSON.parse(request.responseText);
  db.contracts=contracts().filter(row=>row.id!==contract.id);
  db.nextContractSequence=result.nextContractSequence;revision=result.revision;
 }catch{
  alert(({en:'Deletion not confirmed. Review the current contract.',ru:'Удаление не подтверждено. Проверьте текущую версию договора.',es:'Eliminación sin confirmar. Revise la versión actual del contrato.'})[lang]);
  const state=api('GET');db=state.data;revision=state.revision;
 }
 returnClient('Contracts');
}
function contractAction(cid,action){const d=contracts().find(x=>x.id===cid);if(!d)return;if(action==='view')showContract(d);if(action==='edit')editContract(cid);if(action==='duplicate'){contractBaseRevision=revision;contractDraft={...structuredClone(d),id:id(),number:nextContractNumber(),status:'',date:today()};go('ContractEditor')}if(action==='delete'){if(d.status==='Signed')return;const expectedRevision=revision;foxDialog('Delete contract?',`<p>${esc(d.number)} — ${esc(t('This action cannot be undone.'))}</p>`,'Confirm deletion',()=>deleteContract(d,expectedRevision),true)}if(action==='sign'){if(!['Draft','Sent','Awaiting Signature'].includes(d.status))return;if(![d.client,d.address,d.contractorAddress,d.contractorPhone,d.insurance,d.scope,d.start,d.end,d.date,d.payment,d.subcontractors].every(x=>String(x||'').trim())||d.end<d.start||(+d.amount>5000&&+d.depositAmount>+d.amount/3+(+d.specialMaterials||0))){alert(t('Fill required fields before marking signed.'));return}const expectedRevision=revision;foxDialog('Mark as Signed',`<p>${t('Confirm signed copy exists?')}</p>`,'Mark as Signed',()=>recordSignedCopy(d,expectedRevision))}}
function contractsList(c=null){const list=contracts().filter(d=>!c||d.clientId===c.id);return `<div class="panel scroll"><div class="top"><h3>${t('Contracts')}</h3><div class="row"><button onclick="chooseContract()">+ ${t('Create contract')}</button>${c?'':'<button class="secondary" onclick="go(\'ContractTemplate\')">'+t('Contract template')+'</button>'}</div></div><table><tr>${['Contract number','Project','Client','Total','Status'].map(k=>`<th>${t(k)}</th>`).join('')}<th></th></tr>${list.map(d=>`<tr><td>${esc(d.number)}</td><td>${esc(d.project)}</td><td>${esc(d.client)}</td><td>${usd(d.amount)}</td><td class="${d.status==='Signed'?'invoice-paid':d.status==='Cancelled'?'invoice-unpaid':'invoice-draft'}">${esc(t(d.status||''))}${statusReminderHTML('contract',d.status)}</td><td>${[['view','View'],...(['Signed','Cancelled'].includes(d.status)?[]:[['edit','Edit'],['sign','Mark as Signed'],['delete','Delete']]),['duplicate','Duplicate']].map(([a,l])=>`<button class="${a==='delete'?'danger delete-control':'secondary'}" aria-label="${esc(t(l))}" data-id="${esc(d.id)}" onclick="contractAction(this.dataset.id,'${a}')">${a==='delete'?deleteControlContent(t(l)):t(l)}</button>`).join(' ')}</td></tr>`).join('')||`<tr><td colspan="6">${t('No records')}</td></tr>`}</table></div>`}

Object.assign(dict,{'Projects':'Проекты','New project':'Новый проект','Edit project':'Редактировать проект','Planned':'Запланирован','In Progress':'В работе','On Hold':'Приостановлен','Completed':'Завершён','Project details':'Информация о проекте','Link documents':'Привязать документы','Unassigned':'Не привязано','Unassigned records':'Непривязанные записи','No project':'Без проекта','Project budget':'Согласованная стоимость','Project receipts':'Получено по проекту','Project remaining':'Осталось получить','Project costs':'Фактические материалы','Cash less materials':'Получено за вычетом материалов','Projected less materials':'Стоимость за вычетом текущих материалов','A signed contract replaces its accepted estimate. Drafts are excluded. Labor, future costs and taxes are not included.':'Подписанный договор заменяет стоимость связанной принятой сметы. Черновики не учитываются. Показатели не включают труд, будущие расходы и налоги.','Choose project':'Выберите проект','Delete project?':'Удалить проект?','Project has linked records':'Сначала отвяжите документы и расходы.','Tasks':'Задачи','Add task':'Добавить задачу','Task name':'Название задачи','Project notes':'Заметки по проекту','Assign':'Привязать','Project documents':'Документы проекта','Material expenses':'Расходы на материалы','Invalid project':'Укажите клиента, название и корректные даты.','Client cannot be changed':'Клиента проекта нельзя изменить после создания.','Linked through estimate':'Привязано через смету','Back to projects':'К списку проектов','Project assignment':'Привязка к проекту','Open project':'Открыть проект','All projects':'Все проекты','Project status':'Статус проекта','Unassigned documents remain in the client card.':'Непривязанные документы остаются в карточке клиента.','Multiple signed contracts for one estimate — review required.':'Несколько подписанных договоров для одной сметы — проверьте данные.'});
const projectSelections=new Map();
let activeProject=null, projectFilter='', projectTab='Overview';
const projects=()=>db.projects||(db.projects=[]);
function projectOwner(p){return db.clients.find(c=>c.id===p.clientId)}
function projectOf(d){if(d.estimateId){const e=db.estimates.find(x=>x.id===d.estimateId);if(e?.projectId)return e.projectId}return d.projectId||''}
function projectDocs(p){return {es:db.estimates.filter(d=>belongs(d,p.clientId)&&projectOf(d)===p.id),ins:db.invoices.filter(d=>belongs(d,p.clientId)&&projectOf(d)===p.id),cs:contracts().filter(d=>d.clientId===p.clientId&&projectOf(d)===p.id),xs:(projectOwner(p)?.expenses||[]).filter(x=>x.projectId===p.id)}}
function projectNumbers(p,docs=projectDocs(p)){
 // Use the server-calculated totals for persisted records whenever the
 // snapshot revision matches. Keep the local calculation for draft/legacy UI.
 const cached=typeof projectFinanceCache!=='undefined'&&projectFinanceCache?.revision===revision&&projectFinanceCache.company===ownerProfile.companyId?projectFinanceCache.items[p.id]:null;
 if(cached)return {budget:cached.budgetCents,paid:cached.receivedCents,cost:cached.actualCostCents,billed:cached.billedCents,remaining:cached.outstandingContractCents,unpaid:cached.unpaidInvoiceCents,unbilled:cached.unbilledCents,conflict:cached.contractConflict};
 const {es,ins,cs,xs}=docs;
 let budget=approvedChanges(p), conflict=false;
 for(const estimate of es){
  const signed=cs.filter(c=>c.estimateId===estimate.id && c.status==='Signed');
  if(signed.length>1) conflict=true;
  if(signed.length===1) budget+=cents(signed[0].amount);
  else if(estimate.status==='Accepted') budget+=cents(sum(estimate));
 }
 for(const contract of cs){
  if(contract.status==='Signed' && !es.some(e=>e.id===contract.estimateId)) budget+=cents(contract.amount);
 }
 let paid=0, billed=0, unpaid=0;
 for(const invoice of ins){
  const receipts=received(invoice);
  paid+=receipts;
  if(['Draft','Cancelled','Void'].includes(invoice.status)) continue;
  const amount=invoiceAmount(invoice);
  billed+=amount;
  unpaid+=Math.max(0,amount-receipts);
 }
 const cost=xs.reduce((total,expense)=>total+cents(expense.amount),0);
 return {budget,paid,cost,billed,remaining:Math.max(0,budget-paid),unpaid,unbilled:Math.max(0,budget-billed),conflict};
}
function projectSelect(cid,value=''){return `<option value="">${t('No project')}</option>`+projects().filter(p=>p.clientId===cid).map(p=>`<option value="${esc(p.id)}" ${p.id===value?'selected':''}>${esc(p.name)}</option>`).join('')}
function projectForm(pid='',cid=''){const expected=revision, projectId=pid||crypto.randomUUID();const p=projects().find(x=>x.id===pid);const d=p||{clientId:cid,name:'',address:db.clients.find(c=>c.id===cid)?.address||'',status:'',start:'',end:'',notes:''};foxDialog(p?'Edit project':'New project',`<label>${t('Client')}</label><select id="prClient" ${p?'disabled':''}><option value="">—</option>${db.clients.map(c=>`<option value="${esc(c.id)}" ${d.clientId===c.id?'selected':''}>${esc(c.name)}</option>`).join('')}</select>${[['name','Project name','text'],['address','Property address','text'],['start','Start date','date'],['end','Planned completion','date'],['completedDate','Actual completion','date']].map(([k,l,ty])=>`<p><label>${t(l)}</label><input id="pr${k}" type="${ty}" value="${esc(d[k])}"></p>`).join('')}${statusField('project','prStatus',d.status)}<p><label>${t('Project notes')}</label><textarea id="prNotes">${esc(d.notes)}</textarea></p>`,'Save changes',()=>{const v={clientId:$('prClient').value,name:$('prname').value.trim(),address:$('praddress').value.trim(),start:$('prstart').value,end:$('prend').value,completedDate:$('prStatus').value==='Completed'?($('prcompletedDate').value||today()):'',status:$('prStatus').value,notes:$('prNotes').value};if(!requireStatus('project',v.status,'prStatus'))return false;if(!db.clients.some(c=>c.id===v.clientId)||!v.name||(v.start&&v.end&&v.start>v.end)){alert(t('Invalid project'));return false}if(!writeResource('PUT','projects/'+encodeURIComponent(projectId),v,expected))return false;openProject(projectId);return true})}
function projectList(cid=''){
 let totals=new Map();
 try{
  const report=loadProjectFinancials();
  if(report)totals=new Map(report.items.map(item=>[item.id,item.financials]));
 }catch{/* Project links remain available if the report cannot be loaded. */}
 const query=projectFilter.toLowerCase();
 const list=projects().filter(p=>(!cid||p.clientId===cid)&&
  (!query||[p.name,p.address,projectOwner(p)?.name].join(' ').toLowerCase().includes(query)));
 const headers=['Project','Client','Status','Project budget','Project remaining'];
 const records=list.map(project=>{
  const finances=totals.get(project.id);
  return {
   values:[esc(project.name),esc(projectOwner(project)?.name||'—'),`<span>${esc(t(project.status||''))}</span>${statusReminderHTML('project',project.status)}`,
    finances?usd(dollars(finances.budgetCents)):'—',
    finances?usd(dollars(finances.outstandingContractCents)):'—'],
   actions:`<button data-id="${esc(project.id)}" onclick="openProject(this.dataset.id)">${t('Open')}</button>
    <button type="button" class="danger delete-control" aria-label="${esc(t('Delete'))}" data-id="${esc(project.id)}" onclick="projectDelete(this.dataset.id)">${deleteControlContent(t('Delete'))}</button>`
  };
 });
 const searchLabel=t('Search clients')+' / '+t('Project');
 return `<div class="panel scroll"><div class="top"><h3>${t('Projects')}</h3>
  <button data-cid="${esc(cid)}" onclick="projectForm('',this.dataset.cid)">+ ${t('New project')}</button></div>
  <input type="search" aria-label="${esc(searchLabel)}" placeholder="${esc(searchLabel)}"
   value="${esc(projectFilter)}" onchange="projectFilter=this.value;render()">
  ${recordTable(headers,records)}</div>`;
}

function openProject(pid){projectQuickContext=null;const p=projects().find(x=>x.id===pid);if(!p)return;activeProject=pid;activeClient=p.clientId;taskFilter='';noteSearch='';fileCategory='';fileFrom='';fileTo='';filePage=0;projectTab='Overview';go('ProjectCard');window.scrollTo(0,0)}
function projectBack(){activeProject=null;go('Projects')}
Object.assign(dict,{'Project cannot be deleted':'Проект нельзя удалить','Remove or unlink documents, expenses, appointments and change orders before deleting the project.':'Перед удалением проекта удалите или отвяжите документы, расходы, встречи и допработы.','The project’s tasks will also be deleted.':'Задачи проекта тоже будут удалены.'});
Object.assign(spanish,{'Project cannot be deleted':'No se puede eliminar el proyecto','Remove or unlink documents, expenses, appointments and change orders before deleting the project.':'Elimine o desvincule los documentos, gastos, citas y órdenes de cambio antes de eliminar el proyecto.','The project’s tasks will also be deleted.':'También se eliminarán las tareas del proyecto.'});
function projectDelete(projectId=activeProject){
 const matches=projects().filter(project=>String(project.id)===String(projectId));
 if(matches.length!==1)return;
 const [project]=matches;
 const expected=revision;
 if(project.internalNotes?.length||project.calendarEvents?.length||changeOrders(project).length||Object.values(projectDocs(project)).some(rows=>rows.length)){
  foxDialog('Project cannot be deleted',`<p><strong>${esc(project.name)}</strong></p>
   <p>${t('Remove or unlink documents, expenses, appointments and change orders before deleting the project.')}</p>`,'OK',()=>true);
  return;
 }
 foxDialog('Delete project?',`<p><strong>${esc(project.name)}</strong></p>
  ${project.tasks?.length?`<p>${t('The project’s tasks will also be deleted.')}</p>`:''}
  <p>${t('This action cannot be undone.')}</p>`,'Confirm deletion',()=>{
   if(!writeResource('DELETE','projects/'+encodeURIComponent(project.id),{},expected))return false;
   if(page==='ProjectCard')projectBack();
   else render();
   return true;
  },true);
}
const projectLinkCopy={
 en:{estimate:'Add existing estimate',invoice:'Add existing invoice',empty:'No unassigned documents for this client.',choose:'Choose a saved document',group:'The invoice is linked to an estimate. The estimate and all its linked documents will be assigned together. Existing amounts, statuses and payments will not change.',estimateGroup:'Any invoices and contracts linked to this estimate will follow it. Existing amounts, statuses and payments will not change.',conflict:'A linked document is assigned to another project or client. Review its assignment first.'},
 ru:{estimate:'Добавить существующую смету',invoice:'Добавить существующий инвойс',empty:'У этого клиента нет непривязанных документов.',choose:'Выберите сохранённый документ',group:'Инвойс связан со сметой. Смета и все связанные документы будут привязаны вместе. Суммы, статусы и платежи не изменятся.',estimateGroup:'Связанные со сметой инвойсы и договоры будут привязаны вместе с ней. Суммы, статусы и платежи не изменятся.',conflict:'Связанный документ относится к другому проекту или клиенту. Сначала проверьте его привязку.'},
 es:{estimate:'Añadir presupuesto existente',invoice:'Añadir factura existente',empty:'Este cliente no tiene documentos sin asignar.',choose:'Seleccione un documento guardado',group:'La factura está vinculada a un presupuesto. El presupuesto y todos sus documentos se asignarán juntos. Los importes, estados y pagos no cambiarán.',estimateGroup:'Las facturas y contratos vinculados al presupuesto se asignarán con él. Los importes, estados y pagos no cambiarán.',conflict:'Un documento vinculado pertenece a otro proyecto o cliente. Revise primero su asignación.'}
};
function projectLinkText(key){return projectLinkCopy[lang]?.[key]||projectLinkCopy.en[key]}
function assignmentSource(d){return d.estimateId?db.estimates.find(e=>e.id===d.estimateId):null}
function projectLinkConflict(d,p,targetId){
 const source=assignmentSource(d)||d;
 return !belongs(source,p.clientId)||[...db.invoices,...contracts(),...(db.archivedInvoices||[])].some(x=>
  x.estimateId===source.id&&((x.clientId&&x.clientId!==p.clientId)||(x.projectId&&x.projectId!==targetId)));
}
function unassignedProjectDocuments(p,kind){
 return (kind==='estimate'?db.estimates:db.invoices).filter(d=>belongs(d,p.clientId)&&!projectOf(d)&&!d.changeOrderId);
}
function projectAttachExisting(kind){
 const p=projects().find(x=>x.id===activeProject);if(!p)return;
 const expected=revision, docs=unassignedProjectDocuments(p,kind);
 if(!docs.length){foxDialog(projectLinkText(kind),'<p>'+esc(projectLinkText('empty'))+'</p>','Back',()=>true);return}
 const label=d=>[d.number||d.project||d.id,kind==='invoice'?d.project:'',t(kind==='invoice'?invStatus(d):d.status||''),usd(kind==='estimate'?sum(d):dollars(invoiceAmount(d)))].filter(Boolean).join(' · ');
 foxDialog(projectLinkText(kind),`<label for="existingProjectDocument">${esc(projectLinkText('choose'))}</label><select id="existingProjectDocument" required onchange="projectAttachNote('${kind}')"><option value="">—</option>${docs.map(d=>`<option value="${esc(d.id)}">${esc(label(d))}</option>`).join('')}</select><p id="existingProjectNote" class="muted" role="status"></p>`,'Assign',()=>{
  const field=$('existingProjectDocument'),d=docs.find(x=>x.id===field.value);
  if(!d){field.reportValidity();return false}
  if((kind==='estimate'||assignmentSource(d))&&projectLinkConflict(d,p,p.id)){alert(projectLinkText('conflict'));return false}
  if(!writeResource('PUT','projects/'+encodeURIComponent(p.id)+'/assignments/'+kind+'/'+encodeURIComponent(d.id),{projectId:p.id},expected))return false;
  projectTab=kind==='estimate'?'Estimates':'Invoices';projectCard();return true;
 });
}
function projectAttachNote(kind){
 const d=(kind==='estimate'?db.estimates:db.invoices).find(x=>x.id===$('existingProjectDocument').value);
 $('existingProjectNote').textContent=d?(kind==='estimate'?projectLinkText('estimateGroup'):assignmentSource(d)?projectLinkText('group'):''):'';
}
function projectAssign(kind,rid){
 const expected=revision,p=projects().find(x=>x.id===activeProject);if(!p)return;const c=projectOwner(p);
 const d=(kind==='expense'?c.expenses||[]:kind==='estimate'?db.estimates:kind==='invoice'?db.invoices:contracts()).find(x=>x.id===rid);
 if(!d||(kind==='contract'&&d.status==='Signed')||d.changeOrderId||(kind!=='expense'&&!belongs(d,p.clientId)))return;
 const source=assignmentSource(d);
 if(source&&(kind!=='invoice'||source.projectId))return;
 foxDialog('Project assignment',`<label>${t('Choose project')}</label><select id="assignProject">${projectSelect(p.clientId,d.projectId||p.id)}</select>${kind==='estimate'||source?`<p class="muted">${esc(projectLinkText(source?'group':'estimateGroup'))}</p>`:''}`,'Save changes',()=>{
  const v=$('assignProject').value;if(v&&!projects().some(x=>x.id===v&&x.clientId===p.clientId)||source&&!v)return false;
  if((kind==='estimate'||source)&&projectLinkConflict(d,p,v)){alert(projectLinkText('conflict'));return false}
  if(!writeResource('PUT','projects/'+encodeURIComponent(p.id)+'/assignments/'+kind+'/'+encodeURIComponent(rid),{projectId:v||null},expected))return false;projectCard();return true
 })
}
function projectCreateEstimate(){const p=projects().find(x=>x.id===activeProject);if(!p)return;newEstimate();Object.assign(draft,{projectId:p.id,project:p.name,address:p.address});editor()}
function projectCreateInvoice(){if(projects().some(p=>p.id===activeProject))newInvoice()}
const taskStatuses=['To Do','In Progress','Completed','On Hold','Cancelled'];
let taskFilter='';
function taskStatus(task){return task.status||(task.done?'Completed':'To Do')}
function projectProgress(p){const tasks=(p.tasks||[]).filter(x=>taskStatus(x)!=='Cancelled');return {total:tasks.length,done:tasks.filter(x=>taskStatus(x)==='Completed').length}}
function projectProgressHTML(p){
 const {total,done}=projectProgress(p),percent=total?Math.round(done/total*100):0;
 return `<section class="panel project-progress"><div class="top"><strong>${t('Project progress')}</strong><span>${total?percent+'%':'—'}</span></div>${total?`<progress max="100" value="${percent}"></progress><small>${done} / ${total} ${t('Tasks')}</small>`:t('No tasks yet')}${total&&done===total&&p.status!=='Completed'?`<button class="secondary" onclick="projectForm(activeProject)">${t('Review and complete project')}</button>`:''}</section>`;
}
function projectTaskDialog(id=''){
 const p=projects().find(x=>x.id===activeProject);if(!p)return;
 const task=(p.tasks||[]).find(x=>x.id===id)||{},expected=revision,taskId=id||crypto.randomUUID();
 const select=(key,label,choices,value)=>`<label>${t(label)}<select id="task${key}">${choices.map(k=>`<option value="${k}" ${k===value?'selected':''}>${k?t(k):'—'}</option>`).join('')}</select></label>`;
 foxDialog(id?'Edit task':'Add task',`<label>${t('Task name')}<input id="taskName" value="${esc(task.name)}" maxlength="300" required></label><label>${t('Description')}<textarea id="taskDescription" maxlength="20000">${esc(task.description)}</textarea></label><div class="grid">${select('Status','Status',['',...taskStatuses],id?taskStatus(task):'')}${select('Priority','Priority',['Low','Medium','High'],task.priority||'Medium')}${[['Start','Start date','start'],['End','Planned completion','end']].map(([id,label,k])=>`<label>${t(label)}<input type="date" id="task${id}" value="${esc(task[k])}"></label>`).join('')}</div>`,'Save changes',()=>{
  const fields={name:$('taskName').value.trim(),description:$('taskDescription').value,status:$('taskStatus').value,priority:$('taskPriority').value,start:$('taskStart').value,end:$('taskEnd').value};
  if(!fields.name||!fields.status||fields.start&&fields.end&&fields.start>fields.end){alert(t('Invalid task'));return false}
  if(!writeResource('PUT','projects/'+encodeURIComponent(p.id)+'/tasks/'+encodeURIComponent(taskId),fields,expected))return false;
  projectTab='Tasks';projectCard();return true;
 });
}
function projectTaskChange(id,action){
 const p=projects().find(x=>x.id===activeProject),task=p?.tasks?.find(x=>x.id===id);if(!task)return;
 const path='projects/'+encodeURIComponent(p.id)+'/tasks/'+encodeURIComponent(id),expected=revision;
 const apply=()=>{if(!writeResource(action==='delete'?'DELETE':action==='up'||action==='down'?'POST':'PUT',path+(['up','down'].includes(action)?'/move':''),['up','down'].includes(action)?{direction:action}:{name:task.name,status:taskStatus(task)==='Completed'?'To Do':'Completed'},expected))return false;projectCard();return true};
 if(action==='delete')foxDialog('Delete task?',`<p>${esc(task.name)}</p>`,'Confirm deletion',apply,true);
 else apply();
}
function projectTasks(p){
 const today=new Date(),day=[today.getFullYear(),String(today.getMonth()+1).padStart(2,'0'),String(today.getDate()).padStart(2,'0')].join('-');
 const tasks=p.tasks||[];
 return `<div class="panel"><div class="top"><button onclick="projectTaskDialog()">+ ${t('Add task')}</button><select aria-label="${t('Status')}" onchange="taskFilter=this.value;projectCard()">${['',...taskStatuses].map(k=>`<option value="${k}" ${taskFilter===k?'selected':''}>${k?t(k):t('All statuses')}</option>`).join('')}</select></div><div class="project-task-list">${tasks.filter(x=>!taskFilter||taskStatus(x)===taskFilter).map(x=>{
 const status=taskStatus(x),overdue=x.end&&x.end<day&&!['Completed','Cancelled'].includes(status),index=tasks.indexOf(x);
 return `<article class="project-task ${overdue?'task-overdue':''}"><div><strong>${esc(x.name)}</strong> <small>${t(status)} · ${t(x.priority||'Medium')}${overdue?' · '+t('Overdue'):''}</small><div class="muted">${esc([x.start,x.end].filter(Boolean).join(' — '))}${x.completedDate?' · '+t('Actual completion')+': '+esc(x.completedDate):''}</div>${x.description?`<p>${esc(x.description)}</p>`:''}</div><div class="row task-actions">${status!=='Cancelled'?`<label><input type="checkbox" style="width:auto" ${status==='Completed'?'checked':''} data-id="${esc(x.id)}" onchange="projectTaskChange(this.dataset.id,'toggle')"> ${t('Completed')}</label>`:''}<button class="secondary" data-id="${esc(x.id)}" onclick="projectTaskDialog(this.dataset.id)">${t('Edit')}</button><button class="secondary" data-id="${esc(x.id)}" aria-label="${t('Move up')}" ${index===0?'disabled':''} onclick="projectTaskChange(this.dataset.id,'up')">↑</button><button class="secondary" data-id="${esc(x.id)}" aria-label="${t('Move down')}" ${index===tasks.length-1?'disabled':''} onclick="projectTaskChange(this.dataset.id,'down')">↓</button><button class="secondary client-delete-button" data-id="${esc(x.id)}" onclick="projectTaskChange(this.dataset.id,'delete')">${t('Delete')}</button></div></article>`;
 }).join('')||`<p class="muted">${t('No records')}</p>`}</div></div>`;
}
let noteSearch='',noteSort='newest';
function noteDialog(id=''){
 const p=projects().find(x=>x.id===activeProject);if(!p)return;
 const note=(p.internalNotes||[]).find(x=>x.id===id)||{},expected=revision,nid=id||crypto.randomUUID();
 foxDialog(id?'Edit note':'Add note',`<label>${t('Title')}<input id="noteTitle" maxlength="300" value="${esc(note.title)}"></label><label>${t('Note')}<textarea id="noteText" rows="6" maxlength="20000">${esc(note.text)}</textarea></label><label><input id="notePinned" type="checkbox" style="width:auto" ${note.pinned?'checked':''}> ${t('Pinned')}</label>`,'Save changes',()=>{
  const fields={title:$('noteTitle').value.trim(),text:$('noteText').value,pinned:$('notePinned').checked};
  if(!fields.title||!fields.text.trim()){alert(t('Title and note required'));return false}
  if(!writeResource('PUT','projects/'+encodeURIComponent(p.id)+'/notes/'+encodeURIComponent(nid),fields,expected))return false;
  projectTab='Notes';projectCard();return true;
 });
}
function deleteNote(id){
 const p=projects().find(x=>x.id===activeProject),n=p?.internalNotes?.find(x=>x.id===id),expected=revision;if(!n)return;
 foxDialog('Delete note?',`<p>${esc(n.title)}</p>`,'Confirm deletion',()=>{
  if(!writeResource('DELETE','projects/'+encodeURIComponent(p.id)+'/notes/'+encodeURIComponent(id),{},expected))return false;projectCard();return true;
 },true);
}
function noteRows(p){
 const query=noteSearch.toLowerCase();
 return [...(p.internalNotes||[])].filter(n=>[n.title,n.text].some(x=>String(x||'').toLowerCase().includes(query))).sort((a,b)=>Number(b.pinned)-Number(a.pinned)||(noteSort==='oldest'?String(a.updated).localeCompare(b.updated):String(b.updated).localeCompare(a.updated))).map(n=>`<article class="project-note"><div class="top"><strong>${n.pinned?'📌 ':''}${esc(n.title)}</strong><div class="row"><button class="secondary" data-id="${esc(n.id)}" onclick="noteDialog(this.dataset.id)">${t('Edit')}</button><button class="secondary client-delete-button" data-id="${esc(n.id)}" onclick="deleteNote(this.dataset.id)">${t('Delete')}</button></div></div><p>${esc(n.text)}</p><small>${t('Created')}: ${esc(new Date(n.created).toLocaleString(lang))} · ${t('Updated')}: ${esc(new Date(n.updated).toLocaleString(lang))}</small></article>`).join('')||`<p class="muted">${t('No records')}</p>`;
}
function projectNotes(p){
 return `<div class="panel"><div class="top"><button onclick="noteDialog()">+ ${t('Add note')}</button><div class="row"><input type="search" aria-label="${t('Search notes')}" placeholder="${t('Search notes')}" value="${esc(noteSearch)}" oninput="noteSearch=this.value;$('projectNoteRows').innerHTML=noteRows(projects().find(x=>x.id===activeProject))"><select aria-label="${t('Sort by date')}" onchange="noteSort=this.value;projectCard()"><option value="newest" ${noteSort==='newest'?'selected':''}>${t('Newest first')}</option><option value="oldest" ${noteSort==='oldest'?'selected':''}>${t('Oldest first')}</option></select></div></div><div id="projectNoteRows">${noteRows(p)}</div></div>`;
}
function projectActivity(p,before=null){
 try{
  const r=new XMLHttpRequest();r.open('GET','/api/v1/projects/'+encodeURIComponent(p.id)+'/activity'+(before?'?before='+before:''),false);r.setRequestHeader('X-FoxFix','local');r.setRequestHeader('X-Company-Id',ownerProfile.companyId);r.send();if(r.status!==200)throw Error();
  const {items}=JSON.parse(r.responseText);
  const value=(amount,status)=>[amount==null?'':usd(dollars(amount)),status?t(status):''].filter(Boolean).join(' · ');
  return `<div class="panel"><p class="muted">${t('History starts with the new activity log.')}</p>${items.map(x=>`<article class="project-note"><small>${esc(new Date(x.created).toLocaleString(lang))}</small><div><strong>${esc(x.kind==='Record changed'?t(x.recordType)+' · '+t(x.action):t(x.kind))}</strong> ${esc(x.label||'')}</div>${x.beforeCents!=null||x.afterCents!=null||x.beforeStatus||x.afterStatus?`<p>${esc(value(x.beforeCents,x.beforeStatus)||'—')} → ${esc(value(x.afterCents,x.afterStatus)||'—')}</p>`:x.before!=null||x.after!=null?`<p>${esc(t(x.before||'—'))} → ${esc(t(x.after||'—'))}</p>`:''}</article>`).join('')||`<p>${t('No records')}</p>`}${before?`<button class="secondary" onclick="projectCard()">${t('Newest first')}</button>`:''}${items.length===100?`<button class="secondary" data-before="${items.at(-1).id}" onclick="$('projectActivityBody').innerHTML=projectActivity(projects().find(x=>x.id===activeProject),this.dataset.before)">${t('Older events')}</button>`:''}</div>`;
 }catch{return `<p role="alert">${t('Activity unavailable')}</p>`}
}
const projectPhotoCategories=['Before','During','After','Issues','Other'];
const projectDocCategories=['Permits','Drawings','Floor Plans','Specifications','Warranties','Material Lists','Other'];
let fileCategory='',fileFrom='',fileTo='',filePage=0,projectFileRows=[];
function projectFileURL(pid,fid=''){return '/api/v1/projects/'+encodeURIComponent(pid)+'/files'+(fid?'/'+encodeURIComponent(fid):'')}
function projectFileHeaders(){return {'X-FoxFix':'local','X-Company-Id':ownerProfile.companyId}}
function fileCategoryOptions(kind,selected,all=false){return (all?['',...(kind==='photo'?projectPhotoCategories:projectDocCategories)]:(kind==='photo'?projectPhotoCategories:projectDocCategories)).map(k=>`<option value="${esc(k)}" ${k===selected?'selected':''}>${t(k||'All categories')}</option>`).join('')}
function projectFiles(p,kind,docs){
 try{
  const r=new XMLHttpRequest();r.open('GET',projectFileURL(p.id),false);for(const [k,v] of Object.entries(projectFileHeaders()))r.setRequestHeader(k,v);r.send();if(r.status!==200)throw Error();
  const items=JSON.parse(r.responseText).items;
  docs.fileCounts=projectFileCounts(items);
  projectFileRows=items.filter(f=>f.kind===kind);
 }catch{return `<div class="panel" role="alert">${t('Files unavailable')}</div>`}
 const rows=projectFileRows.filter(f=>(!fileCategory||f.category===fileCategory)&&(!fileFrom||f.created.slice(0,10)>=fileFrom)&&(!fileTo||f.created.slice(0,10)<=fileTo));
 const count=24;filePage=Math.max(0,Math.min(filePage,Math.ceil(rows.length/count)-1));
 return `<div class="panel"><div class="top"><div class="row"><button onclick="projectFileDialog('${kind}')">+ ${t(kind==='photo'?'Add photos':'Add documents')}</button>${kind==='photo'?`<button class="secondary" onclick="projectFileDialog('photo',true)">${t('Take photo')}</button>`:''}</div><div class="row"><select aria-label="${t('Category')}" onchange="fileCategory=this.value;filePage=0;projectCard()">${fileCategoryOptions(kind,fileCategory,true)}</select><label>${t('From')}<input type="date" value="${esc(fileFrom)}" onchange="fileFrom=this.value;filePage=0;projectCard()"></label><label>${t('To')}<input type="date" value="${esc(fileTo)}" onchange="fileTo=this.value;filePage=0;projectCard()"></label></div></div><div class="${kind==='photo'?'project-gallery':'project-file-list'}">${rows.slice(filePage*count,(filePage+1)*count).map(f=>`<article class="project-file">${f.mime.startsWith('image/')?`<button class="project-photo-preview" data-id="${esc(f.id)}" onclick="previewProjectFile(this.dataset.id)" aria-label="${esc(f.name)}"><img data-project-thumb="${esc(f.id)}" alt="${esc(f.description||f.name)}" loading="lazy"></button>`:''}<strong>${esc(f.name)}</strong><small>${esc(t(f.category))} · ${esc(new Date(f.created).toLocaleDateString(lang))}</small>${f.description?`<p>${esc(f.description)}</p>`:''}<div class="row">${f.mime==='application/pdf'||f.mime.startsWith('image/')?`<button class="secondary" data-id="${esc(f.id)}" onclick="previewProjectFile(this.dataset.id)">${t('View')}</button>`:''}<button class="secondary" data-id="${esc(f.id)}" onclick="downloadProjectFile(this.dataset.id)">${t('Download')}</button><button class="secondary" data-id="${esc(f.id)}" onclick="editProjectFile(this.dataset.id)">${t('Edit')}</button><button class="secondary client-delete-button" data-id="${esc(f.id)}" onclick="deleteProjectFile(this.dataset.id)">${t('Delete')}</button></div></article>`).join('')||`<p class="muted">${t('No records')}</p>`}</div>${rows.length>count?`<div class="row"><button class="secondary" ${filePage===0?'disabled':''} onclick="filePage--;projectCard()">←</button><span>${filePage+1} / ${Math.ceil(rows.length/count)}</span><button class="secondary" ${(filePage+1)*count>=rows.length?'disabled':''} onclick="filePage++;projectCard()">→</button></div>`:''}</div>`;
}
async function loadProjectThumbnails(pid){
 const headers=projectFileHeaders();
 for(const img of $('app').querySelectorAll('[data-project-thumb]')){
  if(!img.isConnected||activeProject!==pid||headers['X-Company-Id']!==ownerProfile.companyId)break;
  try{
   const response=await fetch(projectFileURL(pid,img.dataset.projectThumb)+'?thumbnail=true',{headers});
   if(!response.ok||!img.isConnected)continue;
   const url=URL.createObjectURL(await response.blob());img.onload=img.onerror=()=>URL.revokeObjectURL(url);img.src=url;
  }catch{}
 }
}
function projectFileDialog(kind,camera=false){
 const p=projects().find(x=>x.id===activeProject);if(!p)return;
 const expected=revision,headers=projectFileHeaders();
 const dlg=foxDialog(kind==='photo'?'Add photos':'Add documents',`<label>${t('Choose files')}<input type="file" id="projectUpload" ${camera?'capture="environment"':'multiple'} accept="${kind==='photo'?'image/jpeg,image/png,image/webp':'.pdf,.jpg,.jpeg,.png,.webp,.docx,.xlsx'}"></label><label>${t('Category')}<select id="projectFileCategory">${fileCategoryOptions(kind,'Other')}</select></label><label>${t('Description')}<textarea id="projectFileDescription" maxlength="5000"></textarea></label><p class="muted">${t('Maximum 15 MB per file.')}</p><p role="status" id="projectUploadStatus"></p>`,'Upload',()=>{
  const files=Array.from($('projectUpload').files),category=$('projectFileCategory').value,description=$('projectFileDescription').value;
  if(!files.length)return false;
  const confirm=$('foxConfirm'),cancel=$('foxCancel');confirm.disabled=true;cancel.disabled=true;
  const blockCancel=e=>e.preventDefault();dlg.addEventListener('cancel',blockCancel);
  (async()=>{
   let success=0,failed=[];
   for(const file of files){
    if(!dlg.isConnected||activeProject!==p.id||headers['X-Company-Id']!==ownerProfile.companyId)break;
    try{
     const q=new URLSearchParams({kind,name:file.name,category,description,revision:expected});
     const r=await fetch(projectFileURL(p.id,crypto.randomUUID())+'?'+q,{method:'PUT',headers,body:file});
     if(!r.ok)throw Error((await r.json()).detail||r.status);success++;
    }catch(e){failed.push(file.name+': '+e.message)}
   }
   if(!dlg.isConnected)return;
   confirm.disabled=false;cancel.disabled=false;dlg.removeEventListener('cancel',blockCancel);
   if(failed.length){$('projectUploadStatus').textContent=t('Uploaded')+': '+success+' · '+failed.join('; ');$('projectUpload').value='';if(success){projectTab=kind==='photo'?'Photos':'Documents';projectCard()}return}
   dlg.close();projectTab=kind==='photo'?'Photos':'Documents';fileCategory='';filePage=0;projectCard();
  })();
  return false;
 });
}
async function fetchProjectFile(id){
 const file=projectFileRows.find(f=>f.id===id),pid=activeProject;if(!file)return null;
 try{
  const response=await fetch(projectFileURL(pid,id),{headers:projectFileHeaders()});
  if(!response.ok||activeProject!==pid)throw Error();
  return {file,blob:await response.blob()};
 }catch{alert(t('Files unavailable'));return null}
}
async function downloadProjectFile(id){
 const result=await fetchProjectFile(id);if(!result)return;
 const url=URL.createObjectURL(result.blob),a=document.createElement('a');a.href=url;a.download=result.file.name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
async function previewProjectFile(id){
 const result=await fetchProjectFile(id);if(!result)return;
 const url=URL.createObjectURL(result.blob),dlg=foxDialog('View',`<p>${esc(result.file.name)}</p><div id="projectFilePreview"></div>`,'Close',()=>true);
 dlg.classList.add('project-file-preview-dialog');const el=document.createElement(result.file.mime.startsWith('image/')?'img':'iframe');el.src=url;el.title=result.file.name;$('projectFilePreview').append(el);dlg.addEventListener('close',()=>URL.revokeObjectURL(url),{once:true});
}
function editProjectFile(id){
 const f=projectFileRows.find(x=>x.id===id);if(!f)return;
 const pid=activeProject,expected=revision;
 foxDialog('Edit file',`<label>${t('Name')}<input id="projectFileName" maxlength="240" value="${esc(f.name)}"></label><label>${t('Category')}<select id="projectFileCategory">${fileCategoryOptions(f.kind,f.category)}</select></label><label>${t('Description')}<textarea id="projectFileDescription" maxlength="5000">${esc(f.description)}</textarea></label>`,'Save changes',()=>{
  if(!writeResource('PATCH','projects/'+encodeURIComponent(pid)+'/files/'+encodeURIComponent(id),{name:$('projectFileName').value,category:$('projectFileCategory').value,description:$('projectFileDescription').value},expected))return false;projectCard();return true;
 });
}
function deleteProjectFile(id){
 const f=projectFileRows.find(x=>x.id===id);if(!f)return;
 const pid=activeProject,expected=revision;
 foxDialog('Delete file?',`<p>${esc(f.name)}</p>`,'Confirm deletion',()=>{if(!writeResource('DELETE','projects/'+encodeURIComponent(pid)+'/files/'+encodeURIComponent(id),{},expected))return false;projectCard();return true},true);
}
let projectQuickContext=null;
function projectQuickPayment(p){
 const invoices=projectDocs(p).ins.filter(i=>i.schema===2&&!['Draft','Cancelled','Void'].includes(i.status)&&invoiceAmount(i)>received(i));
 if(!invoices.length){alert(t('No unpaid invoices in this project'));projectQuickContext=null;return}
 foxDialog('Add payment',`<label>${t('Choose invoice')}<select id="quickInvoice">${invoices.map(i=>`<option value="${esc(i.id)}">${esc(i.number||i.id)} · ${usd(dollars(invoiceAmount(i)-received(i)))}</option>`).join('')}</select></label>`,'Continue',()=>{const index=db.invoices.findIndex(i=>i.id===$('quickInvoice').value);if(index<0)return false;paymentPage(index);return true});
}
function projectQuickAction(){
 const p=projects().find(x=>x.id===activeProject);if(!p)return;
 const actions=[['estimate','Create estimate'],['invoice','Create invoice'],['contract','Create contract'],['payment','Add payment'],['expense','Add expense'],['change','New change order'],['task','Add task'],['photo','Add photos'],['document','Add documents'],['note','Add note'],['event','New appointment']];
 const context={pid:p.id,tab:projectTab,scroll:window.scrollY};
 foxDialog('Add',`<div class="project-quick-actions">${actions.map(([key,label])=>`<button type="button" class="secondary" data-action="${key}" onclick="runProjectQuickAction(this.dataset.action)">${t(label)}</button>`).join('')}</div>`,'Close',()=>true);
 pendingQuickContext=context;$('foxConfirm').hidden=true;
}
let pendingQuickContext=null;
function runProjectQuickAction(key){
 const p=projects().find(x=>x.id===activeProject);
 if(!p||pendingQuickContext?.pid!==p.id)return;
 const ctx=pendingQuickContext;pendingQuickContext=null;$('foxDialog')?.close();
 projectQuickContext=ctx;
 const actions={estimate:()=>projectCreateEstimate(),invoice:()=>projectCreateInvoice(),contract:()=>chooseContract(),payment:()=>projectQuickPayment(p),expense:()=>expenseDialog(),change:()=>changeOrderForm(),task:()=>projectTaskDialog(),photo:()=>projectFileDialog('photo'),document:()=>projectFileDialog('document'),note:()=>noteDialog(),event:()=>appointmentForm(p.id)};
 if(!actions[key]){projectQuickContext=null;return}
 actions[key]();
 const dialog=$('foxDialog');
 if(dialog?.open){
  const clear=()=>{if(projectQuickContext===ctx)projectQuickContext=null};
  dialog.addEventListener('cancel',clear,{once:true});$('foxCancel')?.addEventListener('click',clear,{once:true});
 }else if(!['Editor','InvoiceEditor','ContractEditor'].includes(page))projectQuickContext=null;
}
function loadProjectFinancials(pid){
 const url=pid===undefined?'/api/v1/projects?includeFinancials=true':
  '/api/v1/projects/'+encodeURIComponent(pid)+'/financial-summary';
 for(let attempt=0;attempt<2;attempt++){
  const request=new XMLHttpRequest();
  request.open('GET',url,false);
  request.setRequestHeader('X-FoxFix','local');
  request.setRequestHeader('X-Company-Id',ownerProfile.companyId);
  request.send();
  if(request.status===401){location.replace('/');return null}
  if(request.status===409){location.reload();return null}
  if(request.status!==200 && request.status!==404)return null;
  const summary=request.status===200?JSON.parse(request.responseText):null;
  if(summary && summary.revision===revision){if(pid!==undefined){if(projectFinanceCache?.revision!==revision||projectFinanceCache.company!==ownerProfile.companyId)projectFinanceCache={revision,company:ownerProfile.companyId,items:{}};projectFinanceCache.items[pid]=summary;}return summary;}
  const state=api('GET');
  if(state.revision===revision)return null;
  db=state.data;revision=state.revision;
  if(pid!==undefined && !db?.projects?.some(p=>p.id===pid))return null;
 }
 return null;
}
function projectFinancialPanel(n){
 if(!n){
  const message={en:'Financial summary unavailable',es:'Resumen financiero no disponible',ru:'Финансовая сводка недоступна'};
  const retry={en:'Retry',es:'Reintentar',ru:'Повторить'};
  return `<div class="panel" role="status">${message[lang]} <button class="secondary" onclick="projectCard()">${retry[lang]}</button></div>`;
 }
 const short=[['Project total',n.budgetCents],['Received',n.receivedCents],['Expenses',n.actualCostCents],['Payments − expenses',n.cashResultCents]];
 const other=[['Original project value',n.initialBudgetCents],['Approved change orders',n.approvedChangesCents],['Issued invoices',n.billedCents],['Unpaid issued invoices',n.unpaidInvoiceCents],['Remaining to invoice',n.unbilledCents],['Remaining contract amount',n.outstandingContractCents],['Projected profit at current costs',n.projectedProfitCents]];
 const money=v=>v==null?'—':usd(dollars(v));
 const alerts=[['Overpayment',n.overpaymentCents],['Overbilled',n.overbilledCents]].filter(([,v])=>v>0);
 const item=(k,value)=>`<div><dt>${t(k)}</dt><dd>${esc(value)}</dd></div>`;
 return `<section class="panel project-money">
 ${alerts.map(([k,v])=>`<strong role="status">${t(k)}: ${esc(money(v))}</strong>`).join('')}
 ${n.contractConflict?`<strong role="status">${t('Multiple signed contracts for one estimate — review required.')}</strong>`:''}
 <dl class="project-totals">${short.map(([k,v])=>item(k,money(v))).join('')}</dl>
 ${n.compact?'':`<div id="project-extra-metrics" aria-hidden="true"><dl class="project-breakdown">
 ${other.map(([k,v])=>item(k,money(v))).join('')}
 ${item('Projected margin',n.marginPercent==null?'—':n.marginPercent.toLocaleString(lang,{maximumFractionDigits:2})+'%')}
 </dl></div>
 <button type="button" class="metrics-toggle" aria-controls="project-extra-metrics" aria-expanded="false" aria-label="${esc(t('All metrics'))}" aria-describedby="project-cost-note" onclick="toggleProjectMetrics(this)">
 <span>${t('All metrics')}</span><small id="project-cost-note">${t('Only recorded expenses are included.')}</small>
 </button>`}</section>`;
}
function toggleProjectMetrics(button){
 const expand=button.getAttribute('aria-expanded')!=='true';
 button.setAttribute('aria-expanded',String(expand));
 document.getElementById(button.getAttribute('aria-controls')).setAttribute('aria-hidden',String(!expand));
}
function mobileCreate(){
 if(page==='ProjectCard'){projectQuickAction();return}
 const cid=page==='ClientCard'?activeClient:'';
 const options=[
  [businessLedger.addLabel(),()=>{go('Expenses');businessLedger.add()}],
  ['+ Add client',()=>{go('Clients');clientFormDialog()}],
  ['New project',()=>projectForm('',cid)],
  ['Create estimate',()=>{activeProject=null;activeClient=cid||null;newEstimate()}],
  ['Create invoice',()=>{activeProject=null;activeClient=cid||null;newInvoice()}]
 ];
 const dlg=foxDialog('Create','<div class="project-quick-actions">'+options.map(([label])=>`<button class="secondary">${esc(t(label))}</button>`).join('')+'</div>','Close',()=>true);
 $('foxConfirm').hidden=true;
 dlg.querySelectorAll('.project-quick-actions button').forEach((button,i)=>button.onclick=()=>{dlg.close();options[i][1]()});
}
function projectGroups(team){
 return {Overview:[],Finances:['Estimates','Invoices','Expenses','Change Orders'],Work:['Tasks','Schedule',...(team?['Team']:[])],Files:['Contracts','Photos','Documents'],More:['Notes','Activity Log','Link documents']};
}
function resolveProjectSection(groups,key,selection){
 const group=Object.keys(groups).find(k=>k===key||groups[k].includes(key))||'Overview';
 const tabs=groups[group];
 if(!tabs.length)return {group,tab:'Overview'};
 const preferred=key===group?selection[group]:key;
 const tab=tabs.includes(preferred)?preferred:tabs[0];
 selection[group]=tab;
 return {group,tab};
}
function revealProjectTab(){
 const strip=document.querySelector('.project-subtabs');
 const active=strip?.querySelector('[aria-current]');
 if(!active)return;
 const offset=active.getBoundingClientRect().left-strip.getBoundingClientRect().left;
 if(offset<0||offset+active.offsetWidth>strip.clientWidth)
  strip.scrollLeft+=offset+(active.offsetWidth-strip.clientWidth)/2;
}
function switchProjectSection(key){
 const parent=Object.keys(projectGroups(ownerProfile.teamEnabled)).includes(key);
 const previous=projectTab;
 projectTab=key;
 projectCard();
 const tab=document.querySelector((parent?'.project-sections':'.project-subtabs')+' [aria-current]');
 tab?.focus({preventScroll:true});
 if(tab && tab.getBoundingClientRect().top<0)tab.scrollIntoView({block:'start'});
 if(previous!==projectTab)document.querySelector('.project-content')?.classList.add('project-enter');
}
function projectFileCounts(items){
 return {Photos:items.filter(f=>f.kind==='photo').length,Documents:items.filter(f=>f.kind==='document').length};
}
async function fillProjectFileCounts(pid,strip){
 try{
  const response=await fetch(projectFileURL(pid),{headers:projectFileHeaders()});
  if(!response.ok)return;
  const counts=projectFileCounts((await response.json()).items);
  if(!strip.isConnected)return;
  for(const key of ['Photos','Documents']){
   const badge=strip.querySelector('[data-count="'+key+'"]');
   badge.textContent=counts[key];badge.hidden=false;
  }
  revealProjectTab();
 }catch{/* Optional counts should never block the contracts view. */}
}
function projectNavigation(groups,group,p,d){
 const counts={Estimates:d.es.length,Invoices:d.ins.length,Contracts:d.cs.length,Expenses:d.xs.length,'Change Orders':changeOrders(p).length,Tasks:projectProgress(p).total,Notes:p.internalNotes?.length||0,...d.fileCounts};
 const nav=`<div class="project-sections" role="group" aria-label="${t('Project sections')}">${Object.keys(groups).map(k=>`<button ${group===k?'aria-current="true"':''} onclick="switchProjectSection('${k}')">${t(k)}</button>`).join('')}</div>`;
 if(group==='Overview')return nav;
 const short={ru:{'Change Orders':'Допработы',Photos:'Фото','Activity Log':'История','Link documents':'Привязка'},es:{'Change Orders':'Cambios','Activity Log':'Historial','Link documents':'Vincular'},en:{'Activity Log':'History','Link documents':'Link'}}[lang]||{};
 return nav+`<div class="project-subtabs" role="group" aria-label="${esc(t(group))}">${groups[group].map(key=>
  `<button type="button" ${projectTab===key?'aria-current="true"':''} title="${esc(t(key))}" onclick="switchProjectSection('${key}')">${esc(short[key]||t(key))}<small data-count="${key}" ${counts[key]==null?'hidden':''}>${counts[key]??''}</small></button>`
 ).join('')}</div>`;
}
function projectActionMenu(){
 const dlg=foxDialog('Project actions',`<div class="project-quick-actions">
 <button class="secondary" onclick="this.closest('dialog').close();projectForm(activeProject)">${t('Edit project')}</button>
 <button class="secondary client-delete-button" onclick="this.closest('dialog').close();projectDelete()">${t('Delete')}</button></div>`,'Close',()=>true);
 $('foxConfirm').hidden=true;
}
function projectHeader(p,c){
 const phone=String(c.phone||'').trim(),number=phone.replace(/[^0-9+]/g,'');
 const state=({'Completed':'done','Cancelled':'cancelled','On Hold':'paused','In Progress':'working'})[p.status]||'planned';
 return `<header class="project-head">
 <div class="project-tools noprint"><button class="project-back" onclick="projectBack()">← ${t('Projects')}</button>
 <button class="project-add" onclick="projectQuickAction()">+ ${t('Add')}</button>
 <button class="secondary project-options" aria-label="${t('Project actions')}" aria-haspopup="dialog" onclick="projectActionMenu()">⋮</button></div>
 <div class="project-title"><h1>${esc(p.name)}</h1><span class="project-state ${state}">${esc(t(p.status||''))}</span></div>
 <div class="project-contact"><button onclick="openClientAt(db.clients.findIndex(client=>client.id===activeClient))">${esc(c.name)}</button>
 ${number?`<a href="tel:${number}">${esc(phone)}</a>`:''}
 ${p.address?`<a href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(p.address)}" target="_blank" rel="noopener noreferrer">${esc(p.address)}</a>`:''}</div>
 </header>`;
}
function projectTimeline(p){
 return `<section class="panel project-timeline"><h3>${t('Project details')}</h3>
 <div class="project-dates">${[['Start date',p.start],['Planned completion',p.end],['Actual completion',p.completedDate]].map(([k,v])=>`<span><small>${t(k)}</small>${esc(v||'—')}</span>`).join('')}</div>
 ${p.notes?`<p>${esc(p.notes)}</p>`:''}</section>`;
}
function projectCard(){const restore=projectQuickContext?.pid===activeProject?projectQuickContext:null;if(restore){projectQuickContext=null;projectTab=restore.tab}let n;try{n=loadProjectFinancials(activeProject)}catch{n=null}const p=projects().find(x=>x.id===activeProject);if(!p||!projectOwner(p)){projectBack();return}const c=projectOwner(p),d=projectDocs(p);
 const groups=projectGroups(ownerProfile.teamEnabled);
 const selectionKey=JSON.stringify([ownerProfile.companyId,p.id]);
 const selection=projectSelections.get(selectionKey)||{};
 const {group,tab}=resolveProjectSection(groups,projectTab,selection);
 projectSelections.set(selectionKey,selection);
 const previous=$('app').querySelector('.project-content');
 const sameProject=previous?.dataset.pid===String(p.id);
 const expanded=sameProject&&$('app').querySelector('.metrics-toggle')?.getAttribute('aria-expanded')==='true';
 if(!sameProject||previous.dataset.tab!==tab){fileCategory='';fileFrom='';fileTo='';filePage=0}
 projectTab=tab;
 const assign=(kind,x)=>(kind==='contract'&&x.status==='Signed'||x.changeOrderId)?'':assignmentSource(x)&&(kind!=='invoice'||assignmentSource(x).projectId)?`<small>${t('Linked through estimate')}</small>`:`<button class="secondary" data-id="${esc(x.id)}" onclick="projectAssign('${kind}',this.dataset.id)">${t('Assign')}</button>`;const row=(x,kind,amount,actions)=>`<tr><td>${esc(x.number||x.description||x.project||'—')}</td><td>${kind==='estimate'?estimateStatusHTML(x.status):`<span>${esc(t(kind==='invoice'?invStatus(x):x.status||''))}</span>${kind==='expense'?'':statusReminderHTML(kind,kind==='invoice'?invStatus(x):x.status)}`}</td><td>${usd(amount)}</td><td>${actions} ${assign(kind,x)}</td></tr>`;const table=(rows)=>`<div class="scroll"><table><tr><th>${t('Description')}</th><th>${t('Status')}</th><th>${t('Amount')}</th><th></th></tr>${rows.join('')||`<tr><td colspan="4">${t('No records')}</td></tr>`}</table></div>`;let body='';if(projectTab==='Overview'){body=projectProgressHTML(p)+projectTimeline(p)}else if(projectTab==='Tasks'){body=projectTasks(p)}else if(projectTab==='Estimates'){
 body=`<div class="panel scroll"><div class="top">
  <div class="row"><button class="secondary" onclick="projectAttachExisting('estimate')">${esc(projectLinkText('estimate'))}</button><button onclick="projectCreateEstimate()">${t('+ New estimate')}</button></div></div>
  ${estimateRecordTable(d.es,estimate=>assign('estimate',estimate))}</div>`;
}else if(projectTab==='Invoices'){
 body=`<div class="panel scroll"><div class="top">
  <div class="row"><button class="secondary" onclick="projectAttachExisting('invoice')">${esc(projectLinkText('invoice'))}</button><button onclick="projectCreateInvoice()">+ ${t('New invoice')}</button></div></div>
  ${invoiceRecordTable(d.ins,false,invoice=>assign('invoice',invoice))}</div>`;
}else if(projectTab==='Contracts'){body=`<div class="panel">${table(d.cs.map(x=>row(x,'contract',+x.amount,`<button data-id="${esc(x.id)}" onclick="contractAction(this.dataset.id,'view')">${t('View')}</button>`)))}</div>`}else if(projectTab==='Expenses'){body=`<div class="panel"><button onclick="expenseDialog()">+ ${t('Add expense')}</button>${expenseTable(d.xs)}</div>`}else if(projectTab==='Change Orders'){body=changeOrderList(p)}else if(projectTab==='Schedule'){body=projectCalendar(p)||`<div class="panel">${t('No records')}</div>`}else if(projectTab==='Photos'||projectTab==='Documents'){body=projectFiles(p,projectTab==='Photos'?'photo':'document',d)}else if(projectTab==='Notes'){body=projectNotes(p)}else if(projectTab==='Activity Log'){body='<div id="projectActivityBody">'+projectActivity(p)+'</div>'}else if(projectTab==='Team'){body='<div class="panel" id="projectTeamPanel"></div>'}else{body=`<div class="panel"><p>${t('Unassigned documents remain in the client card.')}</p>${[['Estimates','estimate',db.estimates],['Invoices','invoice',db.invoices],['Contracts','contract',contracts()],['Expenses','expense',c.expenses||[]]].map(([label,kind,arr])=>`<h3>${t(label)}</h3>${table(arr.filter(x=>(kind==='expense'||belongs(x,c.id))&&!projectOf(x)).map(x=>row(x,kind,kind==='estimate'?sum(x):kind==='invoice'?dollars(invoiceAmount(x)):+x.amount,'')))}`).join('')}</div>`}
 $('app').innerHTML=`${projectHeader(p,c)}${statusReminderHTML('project',p.status)}
 ${projectFinancialPanel(n)}
 ${statusAttentionSummary({estimates:d.es,invoices:d.ins,contracts:d.cs,changes:changeOrders(p),projects:[p]},false)}
 ${projectNavigation(groups,group,p,d)}<div class="project-content" data-pid="${esc(p.id)}" data-tab="${projectTab}">${body}</div>`;
 if(expanded){
  const button=$('app').querySelector('.metrics-toggle');
  if(button)toggleProjectMetrics(button);
 }
 revealProjectTab();
 if(projectTab==='Contracts')fillProjectFileCounts(p.id,$('app').querySelector('.project-subtabs'));
 if(projectTab==='Team')renderProjectTeam(p.id);if(['Photos','Documents'].includes(projectTab))loadProjectThumbnails(p.id);if(restore)requestAnimationFrame(()=>window.scrollTo(0,restore.scroll))}


Object.assign(dict,{'Team':'Команда','Website':'Сайт','Preview':'Предпросмотр','Company Settings':'Настройки компании','Owner':'Владелец','Company name':'Название компании','Registration':'Регистрационный номер','Brand color':'Фирменный цвет','Document language':'Язык документов','Company logo':'Логотип','Remove logo':'Удалить логотип','Sign out':'Выйти','Preferred language':'Предпочитаемый язык','Document language is a preference; existing document templates are English.':'Выбранный язык применяется к стандартным заголовкам смет и счетов. Договоры и введённый текст не переводятся автоматически.','Use PNG, JPEG or WebP under 2 MB':'PNG, JPEG или WebP до 2 МБ','Invalid image':'Некорректное изображение'});
const originalEditor=editor;editor=function(){originalEditor();addDocumentSelector(draft)};
const originalInvoiceEditor=invoiceEditor;invoiceEditor=function(){originalInvoiceEditor();addDocumentSelector(invoiceDraft)};
let checkingInvoicePayments=false;
async function checkOpenInvoicePayments(){
 if(checkingInvoicePayments||document.hidden||page!=='InvoiceEditor'||!editingInvoiceBase)return;
 const draft=invoiceDraft,companyId=ownerProfile.companyId,start=revision;
 const current=()=>page==='InvoiceEditor'&&invoiceDraft===draft&&ownerProfile.companyId===companyId&&revision===start;
 const headers={'X-Company-Id':companyId,'X-FoxFix':'local'};
 checkingInvoicePayments=true;
 try{
  const response=await fetch('/api/v1/invoices/'+encodeURIComponent(draft.id)+'/payments',{headers});
  if(!response.ok||!current())return;
  const payments=await response.json();
  if(payments.revision===start||!current())return;
  const snapshot=await fetch('/api/state',{headers});
  if(!snapshot.ok)return;
  const state=await snapshot.json();
  if(current())reconcileInvoiceEditor(state);
 }catch{/* The next visible check or save retries the read. */}
 finally{checkingInvoicePayments=false}
}
window.addEventListener('focus',checkOpenInvoicePayments);
document.addEventListener('visibilitychange',checkOpenInvoicePayments);
setInterval(checkOpenInvoicePayments,10000);


Object.assign(dict,{'Overview':'Обзор','Schedule':'Расписание','Planned completion':'Плановое завершение','Actual completion':'Фактическое завершение','Original project value':'Первоначальная стоимость','Approved change orders':'Утверждённые допработы','Issued invoices':'Выставлено счетов','Projected profit at current costs':'Расчётная прибыль при текущих расходах','Projected margin':'Расчётная рентабельность','Overpayment':'Переплата','Overbilled':'Выставлено сверх бюджета'});
Object.assign(spanish,{'Overview':'Resumen','Schedule':'Cronograma','Planned completion':'Finalización prevista','Actual completion':'Finalización real','Original project value':'Valor original del proyecto','Approved change orders':'Órdenes de cambio aprobadas','Issued invoices':'Facturas emitidas','Projected profit at current costs':'Beneficio proyectado con gastos actuales','Projected margin':'Margen proyectado','Overpayment':'Pago en exceso','Overbilled':'Facturado por encima del presupuesto'});

Object.assign(dict,{'To Do':'Не начато','Low':'Низкий','Medium':'Средний','High':'Высокий','Priority':'Приоритет','Project progress':'Выполнение проекта','No tasks yet':'Задач пока нет','Review and complete project':'Проверить и завершить проект','Edit task':'Редактировать задачу','Invalid task':'Проверьте название и даты задачи','Delete task?':'Удалить задачу?','All statuses':'Все статусы','Move up':'Переместить выше','Move down':'Переместить ниже','Overdue':'Просрочено'});
Object.assign(spanish,{'To Do':'Pendiente','Low':'Baja','Medium':'Media','High':'Alta','Priority':'Prioridad','Project progress':'Progreso del proyecto','No tasks yet':'Aún no hay tareas','Review and complete project':'Revisar y completar el proyecto','Edit task':'Editar tarea','Invalid task':'Revise el nombre y las fechas','Delete task?':'¿Eliminar tarea?','All statuses':'Todos los estados','Move up':'Mover arriba','Move down':'Mover abajo','Overdue':'Vencida'});

Object.assign(dict,{'All day':'Весь день'});Object.assign(spanish,{'All day':'Todo el día'});

Object.assign(dict,{'Activity Log':'История изменений','Add note':'Добавить заметку','Edit note':'Редактировать заметку','Delete note?':'Удалить заметку?','Pinned':'Закрепить','Note':'Заметка','Title':'Заголовок','Title and note required':'Введите заголовок и текст','Search notes':'Поиск заметок','Sort by date':'Сортировка по дате','Newest first':'Сначала новые','Oldest first':'Сначала старые','Created':'Создано','Updated':'Изменено','History starts with the new activity log.':'История записывается с момента запуска новой функции.','Project created':'Проект создан','Project status changed':'Статус проекта изменён','Start date changed':'Дата начала изменена','End date changed':'Дата окончания изменена','Completion date changed':'Фактическая дата изменена','Project budget changed':'Бюджет изменён','added':'добавлено','removed':'удалено','changed':'изменено','estimate':'Смета','invoice':'Счёт','contract':'Договор','expense':'Расход','payment':'Платёж','change order':'Допработа','task':'Задача','note':'Заметка','appointment':'Встреча','Older events':'Более ранние события','Activity unavailable':'История недоступна'});
Object.assign(spanish,{'Activity Log':'Historial de actividad','Add note':'Añadir nota','Edit note':'Editar nota','Delete note?':'¿Eliminar nota?','Pinned':'Fijada','Note':'Nota','Title':'Título','Title and note required':'Introduzca título y texto','Search notes':'Buscar notas','Sort by date':'Ordenar por fecha','Newest first':'Más recientes primero','Oldest first':'Más antiguas primero','Created':'Creado','Updated':'Actualizado','History starts with the new activity log.':'El historial comienza con esta nueva función.','Project created':'Proyecto creado','Project status changed':'Estado del proyecto modificado','Start date changed':'Fecha de inicio modificada','End date changed':'Fecha de finalización modificada','Completion date changed':'Fecha real modificada','Project budget changed':'Presupuesto modificado','added':'añadido','removed':'eliminado','changed':'modificado','estimate':'Presupuesto','invoice':'Factura','contract':'Contrato','expense':'Gasto','payment':'Pago','change order':'Orden de cambio','task':'Tarea','note':'Nota','appointment':'Cita','Older events':'Eventos anteriores','Activity unavailable':'Historial no disponible'});

Object.assign(dict,{'Photos':'Фотографии','Documents':'Документы','Before':'До','During':'В процессе','After':'После','Issues':'Проблемы','Permits':'Разрешения','Drawings':'Чертежи','Floor Plans':'Планировки','Specifications':'Спецификации','Warranties':'Гарантии','Material Lists':'Списки материалов','All categories':'Все категории','Add photos':'Добавить фото','Add documents':'Добавить документы','Take photo':'Сделать фото','Choose files':'Выбрать файлы','Maximum 15 MB per file.':'Максимум 15 МБ на файл.','Upload':'Загрузить','Uploaded':'Загружено','Files unavailable':'Файлы недоступны','Edit file':'Изменить файл','Delete file?':'Удалить файл?','Download':'Скачать','photo':'Фото','document':'Документ','From':'С','To':'По'});
Object.assign(spanish,{'Photos':'Fotos','Documents':'Documentos','Before':'Antes','During':'Durante','After':'Después','Issues':'Problemas','Permits':'Permisos','Drawings':'Planos','Floor Plans':'Planos de planta','Specifications':'Especificaciones','Warranties':'Garantías','Material Lists':'Listas de materiales','All categories':'Todas las categorías','Add photos':'Añadir fotos','Add documents':'Añadir documentos','Take photo':'Tomar foto','Choose files':'Elegir archivos','Maximum 15 MB per file.':'Máximo 15 MB por archivo.','Upload':'Subir','Uploaded':'Subidos','Files unavailable':'Archivos no disponibles','Edit file':'Editar archivo','Delete file?':'¿Eliminar archivo?','Download':'Descargar','photo':'Foto','document':'Documento','From':'Desde','To':'Hasta'});

Object.assign(dict,{'Add':'Добавить','Create estimate':'Создать смету','Create invoice':'Создать счёт','Add payment':'Добавить оплату','Choose invoice':'Выберите счёт','No unpaid invoices in this project':'В проекте нет неоплаченных счетов','Continue':'Продолжить'});
Object.assign(spanish,{'Add':'Añadir','Create estimate':'Crear presupuesto','Create invoice':'Crear factura','Add payment':'Añadir pago','Choose invoice':'Elegir factura','No unpaid invoices in this project':'No hay facturas pendientes en este proyecto','Continue':'Continuar'});

Object.assign(dict,{'Finances':'Финансы','Work':'Работы','Files':'Файлы','More':'Ещё','Notes':'Заметки','All metrics':'Все показатели','Project actions':'Действия с проектом','Create':'Создать','Project sections':'Разделы проекта','Project total':'Стоимость','Payments − expenses':'Получено − расходы','Project details':'Детали проекта'});
Object.assign(spanish,{'Finances':'Finanzas','Work':'Trabajo','Files':'Archivos','More':'Más','Notes':'Notas','All metrics':'Todos los indicadores','Project actions':'Acciones del proyecto','Create':'Crear','Project sections':'Secciones del proyecto','Project total':'Importe','Payments − expenses':'Cobros − gastos','Project details':'Detalles del proyecto'});

window.addEventListener('workspace-create',mobileCreate);
initCalendar();
initChangeOrders();
render();
