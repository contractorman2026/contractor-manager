// Company expenses are workspace records. Client expenses stay on their owners.
const businessLedger=(()=>{
 const labels={
  allShort:['All','Все','Todos'],businessShort:['Business','Компания','Empresa'],
  jobsShort:['Clients & projects','Клиенты и проекты','Clientes y proyectos'],
  addShort:['Business expense','Расход компании','Gasto de empresa'],
  jobAddShort:['Project expense','Расход проекта','Gasto de proyecto'],
  clearShort:['Reset','Сбросить','Restablecer'],
  all:['All expenses','Все расходы','Todos los gastos'],business:['Business expenses','Расходы компании','Gastos de empresa'],
  jobs:['Client & project expenses','Расходы клиентов и проектов','Gastos de clientes y proyectos'],
  add:['Add business expense','Добавить расход компании','Añadir gasto de empresa'],
  jobAdd:['Add project expense','Добавить расход проекта','Añadir gasto de proyecto'],
  vendor:['Vendor / store','Поставщик / магазин','Proveedor / tienda'],payment:['Payment method','Способ оплаты','Método de pago'],
  custom:['New category','Своя категория','Nueva categoría'],period:['Repeat','Повторять','Repetir'],
  once:['One time','Разовый платёж','Una vez'],weekly:['Weekly','Еженедельно','Semanal'],
  monthly:['Monthly','Ежемесячно','Mensual'],yearly:['Yearly','Ежегодно','Anual'],
  cash:['Cash','Наличные','Efectivo'],credit:['Credit card','Кредитная карта','Tarjeta de crédito'],
  debit:['Debit card','Дебетовая карта','Tarjeta de débito'],bank:['Bank transfer','Банковский перевод','Transferencia bancaria'],
  check:['Check','Чек','Cheque'],other:['Other','Другое','Otros'],
  ads:['Advertising','Реклама','Publicidad'],website:['Website & domain','Сайт и домен','Web y dominio'],
  tools:['Tools','Инструменты','Herramientas'],clothing:['Workwear','Рабочая одежда','Ropa de trabajo'],
  vehicle:['Vehicle','Транспорт','Vehículo'],fuel:['Fuel','Топливо','Combustible'],insurance:['Insurance','Страхование','Seguros'],
  licenses:['Licenses','Лицензии','Licencias'],telecom:['Phone & internet','Связь и интернет','Teléfono e internet'],
  subscriptions:['Subscriptions','Подписки','Suscripciones'],rent:['Rent','Аренда','Alquiler'],
  banking:['Bank fees','Банковские комиссии','Comisiones bancarias'],accounting:['Accounting','Бухгалтерия','Contabilidad'],
  wages:['Payroll','Зарплаты','Nóminas'],training:['Training','Обучение','Formación'],
  from:['From','С даты','Desde'],to:['Through','По дату','Hasta'],clear:['Reset filters','Сбросить фильтры','Restablecer filtros'],
  categories:['All categories','Все категории','Todas las categorías'],total:['Total expenses','Всего расходов','Gastos totales'],
  breakdown:['By category','По категориям','Por categoría'],export:['Export to Excel','Экспорт в Excel','Exportar a Excel'],
  source:['Type','Тип','Tipo'],next:['Next payment','Следующий платёж','Próximo pago'],
  log:['Record payment','Внести платёж','Registrar pago'],due:['Recurring payments due','Регулярные платежи к подтверждению','Pagos recurrentes pendientes'],
  reminder:['Confirm each payment here when it is due. Only saved payments count.','Подтверждайте каждый платёж в день оплаты. В расходы попадут только сохранённые платежи.','Confirma cada pago al vencer. Solo se contabilizan los pagos guardados.'],
  hint:['Business expenses affect cash flow only, not individual project margins.','Расходы компании учитываются в общем результате. Прибыль отдельных проектов остаётся прежней.','Los gastos de empresa afectan al flujo de caja sin modificar los márgenes de cada proyecto.'],
  invalid:['Check the dates and required fields.','Проверьте даты и обязательные поля.','Verifica las fechas y los campos obligatorios.'],
  error:['Refresh the page and retry.','Обновите страницу и повторите попытку.','Actualiza la página y vuelve a intentarlo.'],
  duplicate:['This category already exists.','Такая категория уже есть.','La categoría ya existe.'],
  noClient:['Create a client first.','Сначала создайте клиента.','Primero crea un cliente.']
 };
 const tr=k=>labels[k][{en:0,ru:1,es:2}[lang]];
 const categories='ads website tools clothing vehicle fuel insurance licenses telecom subscriptions rent banking accounting wages training other'.split(' ');
 const methods=['cash','credit','debit','bank','check','other'];
 const categoryName=k=>k.startsWith('custom:')?k.slice(7):tr(k);
 const companyCategories=()=>[...categories,...(db.businessCategories||[]).map(x=>'custom:'+x)];
 const money=value=>usd(dollars(value));
 const sumRows=rows=>rows.reduce((v,r)=>v+r.amount,0);
 const option=(id,title,selected)=>`<option value="${esc(id)}" ${id===selected?'selected':''}>${esc(title)}</option>`;
 let company,tab='all',from='',to='',category='';
 function nextDate(x){
  const d=new Date(x.date+'T00:00:00Z');
  if(x.repeat==='weekly')d.setUTCDate(d.getUTCDate()+7);
  else{
   const day=d.getUTCDate();
   d.setUTCMonth(d.getUTCMonth()+(x.repeat==='yearly'?12:1),1);
   const last=new Date(d);last.setUTCMonth(last.getUTCMonth()+1,0);
   d.setUTCDate(Math.min(day,last.getUTCDate()));
  }
  return d.toISOString().slice(0,10);
 }
 function rows(){
  const jobs=new Map(projects().map(p=>[p.id,p.name]));
  const result=(db.businessExpenses||[]).map(x=>({x,kind:'business',amount:x.amountCents,key:x.category,name:categoryName(x.category),method:x.method?tr(x.method):''}));
  for(const client of db.clients)for(const x of client.expenses||[]){
   const key=x.category||'materials';
   result.push({x,kind:'jobs',amount:cents(x.amount),client,project:jobs.get(x.projectId)||t('No project'),key:'job:'+key,name:t(expenseCategories[key]),method:''});
  }
  return result.sort((a,b)=>(b.x.date||'').localeCompare(a.x.date||''));
 }
 function commit(records,expected,newCategory){
  if(expected!==revision||company!==ownerProfile.companyId){alert(tr('error'));return false;}
  const data={...db,businessExpenses:records};
  if(newCategory)data.businessCategories=[...(db.businessCategories||[]),newCategory];
  try{revision=api('PUT',{revision:expected,data}).revision;db=data;}
  catch{alert(tr('error'));return false;}
  render();
  return true;
 }
 function edit(old,renew=false){
  const expected=revision,records=db.businessExpenses||[],x=old||{};
  const fields=`<form id="overheadForm" class="ledger-fields">
   <label>${t('Date')}<input type="date" name="day" required max="${today()}" value="${renew?nextDate(x):x.date||today()}"></label>
   <label>${t('Amount')} ($)<input type="number" inputmode="decimal" min=".01" max="9999999999.99" step=".01" name="amount" required value="${old?dollars(x.amountCents):''}"></label>
   <label>${t('Category')}<select name="category" required><option value="">—</option>${companyCategories().map(k=>option(k,categoryName(k),x.category)).join('')}${option('+','+ '+tr('custom'))}</select></label>
   <label hidden id="customLabel">${tr('custom')}<input name="custom" maxlength="64"></label>
   <label>${tr('vendor')}<input name="vendor" maxlength="300" value="${esc(x.vendor)}"></label>
   <label class="ledger-wide">${t('Description (optional)')}<input name="description" maxlength="300" value="${esc(x.description)}"></label>
   <label>${tr('payment')}<select name="method"><option value="">—</option>${methods.map(k=>option(k,tr(k),x.method)).join('')}</select></label>
   <label>${tr('period')}<select name="repeat">${option('',tr('once'))}${['weekly','monthly','yearly'].map(k=>option(k,tr(k),x.repeat)).join('')}</select></label>
   <small class="ledger-wide muted" id="recurrenceHelp">${tr('reminder')}</small>
   <div id="ledgerError" class="ledger-wide" role="alert"></div></form>`;
  const dlg=foxDialog(old&&!renew?'Edit expense':tr('add'),fields,'Save changes',null,false,{form:'overheadForm'});
  const form=$('overheadForm'),f=form.elements;
  f.category.onchange=()=>{f.custom.required=f.category.value==='+';$('customLabel').hidden=!f.custom.required;};
  f.repeat.onchange=()=>{$('recurrenceHelp').hidden=!f.repeat.value;};f.repeat.onchange();
  form.onsubmit=event=>{
   event.preventDefault();
   const custom=f.category.value==='+'?f.custom.value.trim():'';
   const value=cents(f.amount.value);
   const fail=msg=>{$('ledgerError').textContent=tr(msg);};
   if(!cashChartDate(f.day.value)||f.day.value>today()||!Number.isSafeInteger(value)||value<1||(f.category.value==='+'&&!custom)||(renew&&f.day.value<=x.date))return fail('invalid');
   if(custom&&companyCategories().some(k=>categoryName(k).toLowerCase()===custom.toLowerCase()))return fail('duplicate');
   const entry={id:old&&!renew?x.id:'biz-'+crypto.randomUUID(),date:f.day.value,amountCents:value,
    category:custom?'custom:'+custom:f.category.value,description:f.description.value.trim(),vendor:f.vendor.value.trim(),method:f.method.value,repeat:f.repeat.value};
   const updated=records.map(r=>r.id!==x.id?r:renew?{...r,repeat:''}:entry);
   if(!old||renew)updated.push(entry);
   if(commit(updated,expected,custom))dlg.close();
  };
 }
 function remove(x){
  const expected=revision;
  foxDialog('Remove expense?',`<p>${esc(x.date)} · ${esc(categoryName(x.category))} · <strong>${money(x.amountCents)}</strong></p><p>${esc(x.vendor)} ${esc(x.description)}</p>`,'Delete',
   ()=>commit(db.businessExpenses.filter(e=>e.id!==x.id),expected),true);
 }
 function addJob(){
  if(!db.clients.length)return alert(tr('noClient'));
  const expected=revision;
  const dlg=foxDialog('Add expense',`<label>${t('Client')}<select id="ledgerClient"><option value="">—</option>${db.clients.map((c,i)=>option(i,c.name)).join('')}</select></label><div id="ledgerJob"></div>`,'Save changes',()=>{
   if(!$('ledgerClient').value||!storeExpense(db.clients[$('ledgerClient').value],dlg,null,expected))return false;
   render();return true;
  });
  $('foxConfirm').disabled=true;
  $('ledgerClient').onchange=e=>{
   const c=db.clients[e.target.value];
   $('ledgerJob').innerHTML=c?expenseFields(c):'';$('foxConfirm').disabled=!c;
  };
 }
 async function exportSheet(list){
  const header=[t('Date'),tr('source'),t('Category'),t('Client'),t('Project'),t('Description'),tr('vendor'),tr('payment'),'USD'];
  const selected=list.map(r=>[String(r.x.id),tr(r.kind),r.name,r.method]);
  try{
   const res=await fetch('/api/v1/expenses/export',{method:'POST',headers:{'X-FoxFix':'local','X-Company-Id':company,'Content-Type':'application/json'},body:JSON.stringify({revision,header,selected})});
   if(!res.ok||company!==ownerProfile.companyId)throw Error();
   downloadPDF(new File([await res.blob()],'Expenses-'+today()+'.xlsx'));
  }catch{alert(tr('error'));}
 }
 function ledgerLabel(key){
  return `<span class="ledger-long">${tr(key)}</span><span class="ledger-short">${tr(key+'Short')}</span>`;
 }
 function render(){
  if(company!==ownerProfile.companyId){company=ownerProfile.companyId;tab='all';from=to=category='';}
  const all=rows(),scope=all.filter(r=>tab==='all'||r.kind===tab);
  const options=new Map(scope.map(r=>[r.key,r.name]));
  if(!options.has(category))category='';
  const filtered=scope.filter(r=>(!category||r.key===category)&&(!from||r.x.date>=from)&&(!to||r.x.date&&r.x.date<=to));
  const total=sumRows(filtered),byCategory=new Map();
  for(const r of filtered)byCategory.set(r.name,(byCategory.get(r.name)||0)+r.amount);
  const due=all.filter(r=>r.kind==='business'&&r.x.repeat&&nextDate(r.x)<=today());
  const actions=i=>`<button class="secondary" data-receipt="${i}">${receiptWords[lang][0]}</button>
    <button class="secondary" data-edit="${i}">${t('Edit')}</button>
    <button class="danger" data-remove="${i}">${t('Delete')}</button>`;
  const records=filtered.map((r,i)=>({values:[esc(r.x.date||'—'),`<strong>${esc(r.name)}</strong><small>${esc(r.client?r.client.name+' · '+r.project:tr('business'))}</small>`,
   esc([r.x.vendor,r.x.description].filter(Boolean).join(' · ')||'—')+`<small>${[esc(r.method),r.kind==='business'&&r.x.repeat?tr(r.x.repeat)+' · '+tr('next')+' '+nextDate(r.x):''].filter(Boolean).join(' · ')}</small>`,
   `<strong>${money(r.amount)}</strong>`],actions:actions(i)}));
  const host=$('app');
  host.innerHTML=`<div class="ledger">
   <div class="top"><h1>${t('Expenses')}</h1><div class="row">
    <button id="ledgerNew" aria-label="${tr('add')}">+ ${ledgerLabel('add')}</button><button id="ledgerJobNew" aria-label="${tr('jobAdd')}" class="secondary">+ ${ledgerLabel('jobAdd')}</button></div></div>
   <p class="muted">${tr('hint')}</p>
   ${dashboardRefreshFailed?`<p role="alert">${tr('error')}</p>`:''}
   ${due.length&&tab!=='jobs'?`<section class="panel"><h3>${tr('due')}</h3>${due.map((r,i)=>`<div class="top"><span>${nextDate(r.x)} · ${esc(r.x.vendor||r.name)} · ${money(r.amount)}</span><button data-renew="${i}">${tr('log')}</button></div>`).join('')}</section>`:''}
   <div class="ledger-tabs">${['all','business','jobs'].map(k=>`<button data-scope="${k}" aria-label="${tr(k)}" aria-pressed="${k===tab}" class="${k===tab?'':'secondary'}">${ledgerLabel(k)}</button>`).join('')}</div>
   <section class="panel">
    <div class="ledger-filters">
     <label>${tr('from')}<input type="date" id="ledgerFrom" value="${from}"></label>
     <label>${tr('to')}<input type="date" id="ledgerTo" value="${to}"></label>
     <label>${t('Category')}<select id="ledgerCategory">${option('',tr('categories'))}${[...options].map(([k,v])=>option(k,v,category)).join('')}</select></label>
     <button class="secondary" id="ledgerClear" aria-label="${tr('clear')}">${ledgerLabel('clear')}</button>
    </div>
    ${from&&to&&from>to?`<p role="alert">${tr('invalid')}</p>`:''}
    <div class="ledger-summary"><div><span class="muted">${tr('total')} · ${filtered.length}</span><div class="metric">${money(total)}</div></div>
    <div class="ledger-bars" aria-label="${tr('breakdown')}">${[...byCategory].sort((a,b)=>b[1]-a[1]).map(([name,v])=>`<div><span>${esc(name)}</span><meter min="0" max="${total||1}" value="${v}"></meter><b>${money(v)}</b></div>`).join('')}</div></div>
    <button class="secondary" id="ledgerExport" ${filtered.length?'':'disabled'}>${tr('export')} (.xlsx)</button>
   </section>
   <section class="panel">${recordTable(['Date','Category','Description','Amount'],records,'ledger-table')}</section></div>`;
  $('ledgerNew').onclick=()=>edit();$('ledgerJobNew').onclick=addJob;
  $('ledgerExport').onclick=()=>exportSheet(filtered);
  $('ledgerClear').onclick=()=>{from=to=category='';render();};
  $('ledgerFrom').onchange=e=>{from=e.target.value;render();};
  $('ledgerTo').onchange=e=>{to=e.target.value;render();};
  $('ledgerCategory').onchange=e=>{category=e.target.value;render();};
  const bind=(key,fn)=>host.querySelectorAll('[data-'+key+']').forEach(b=>b.onclick=()=>fn(b.dataset[key]));
  bind('scope',v=>{tab=v;category='';render();});
  bind('renew',i=>edit(due[i].x,true));
  bind('receipt',i=>expenseReceiptDialog(filtered[i].x.id));
  for(const key of ['edit','remove'])bind(key,i=>{
   const {x,client}=filtered[i];
   if(client){activeClient=client.id;activeProject=null;return key==='edit'?expenseDialog(x.id):removeExpense(x.id);}
   return key==='edit'?edit(x):remove(x);
  });
 }
 return {render,nextDate,addLabel:()=>tr('add'),add:()=>edit()};
})();
