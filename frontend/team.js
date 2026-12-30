const teamWords={en:['Companies & team','New company','Company name','Create','Switch','Team members','Name','Email','Initial password (12+ characters)','Role','Language','Add member','Active','Assigned project IDs (comma-separated)','New password (optional)','Save','Activity log','Read-only access for employees in this release.','Request failed. Check fields or reload.','Manager','Estimator','Worker','Current workspace','Switch company? Unsaved form changes will be lost.'],ru:['Компании и сотрудники','Новая компания','Название компании','Создать','Переключить','Сотрудники','Имя','Email','Начальный пароль (от 12 символов)','Роль','Язык','Добавить сотрудника','Активен','ID назначенных проектов (через запятую)','Новый пароль (необязательно)','Сохранить','Журнал действий','В этой версии сотрудники имеют доступ только для просмотра.','Ошибка запроса. Проверьте поля или обновите страницу.','Менеджер','Эстиматор','Рабочий','Текущая компания','Переключить компанию? Несохранённые изменения формы будут потеряны.'],es:['Empresas y equipo','Nueva empresa','Nombre de empresa','Crear','Cambiar','Equipo','Nombre','Correo','Contraseña inicial (12+ caracteres)','Rol','Idioma','Agregar miembro','Activo','ID de proyectos asignados (separados por comas)','Nueva contraseña (opcional)','Guardar','Registro de actividad','Acceso de solo lectura para empleados en esta versión.','Error. Revise los campos o recargue.','Gerente','Estimador','Trabajador','Empresa actual','¿Cambiar empresa? Se perderán cambios sin guardar.']};
async function teamApi(path,body){const r=await fetch('/api/v1/'+(path==='companies'?path:path==='switch'?'companies/switch':'team/'+path),{method:body?'POST':'GET',headers:{'X-FoxFix':'local','X-Company-Id':ownerProfile.companyId,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});if(!r.ok)throw Error(String(r.status));return r.json()}
const moduleWords={en:['Modules','Team Management','Enable employees and project assignments','Changing this setting reloads the page. Save any unsaved changes first.','Save module setting','Companies'],ru:['Модули','Управление сотрудниками','Разрешить вход сотрудников и назначение проектов','Страница будет перезагружена. Сначала сохраните несохранённые изменения.','Сохранить настройку','Компании'],es:['Módulos','Gestión de empleados','Permitir acceso de empleados y asignaciones','La página se recargará. Guarde primero los cambios pendientes.','Guardar configuración','Empresas']};
const companyCreationWords={
 en:['Add another company','The new company gets its own workspace for clients, projects and documents.'],
 ru:['Добавить другую компанию','У новой компании будет отдельное пространство для клиентов, проектов и документов.'],
 es:['Añadir otra empresa','La nueva empresa tendrá un espacio propio para clientes, proyectos y documentos.']
};
const teamOldSettings=companySettings;companySettings=function(){teamOldSettings();const w=teamWords[lang]||teamWords.en;const mw=moduleWords[lang]||moduleWords.en;const [addCompany,companyHint]=companyCreationWords[lang]||companyCreationWords.en;const modulePanel=document.createElement('div');modulePanel.className='panel';modulePanel.innerHTML=`<h2>${mw[0]}</h2><label class="assignment-option"><input id="teamEnabled" type="checkbox" ${ownerProfile.teamEnabled?'checked':''}> <span>${mw[1]}<small>${mw[2]}</small></span></label><button id="saveModule">${mw[4]}</button><p id="moduleError" role="alert"></p>`;$('app').append(modulePanel);$('saveModule').onclick=async()=>{if(!confirm(mw[3]))return;try{const r=await fetch('/api/v1/settings/modules',{method:'POST',headers:{'X-FoxFix':'local','X-Company-Id':ownerProfile.companyId,'Content-Type':'application/json'},body:JSON.stringify({teamEnabled:$('teamEnabled').checked})});if(!r.ok)throw Error();location.reload()}catch{$('moduleError').textContent=w[18]}};const panel=document.createElement('div');panel.className='panel';panel.innerHTML=`<h2>${ownerProfile.teamEnabled?w[0]:mw[5]}</h2><p>${w[22]}: ${esc(company().name)}</p><div id="teamCompanies"></div><div class="form-actions"><button type="button" class="secondary" id="openCompanyForm" aria-haspopup="dialog">${addCompany}</button></div><div id="teamModuleContent" ${ownerProfile.teamEnabled?'':'hidden'}><h2>${w[5]}</h2><p class="muted">${w[17]}</p><div id="teamMembers"></div><div class="grid"><div><label>${w[6]}</label><input id="memberName"></div><div><label>${w[7]}</label><input id="memberEmail" type="email"></div><div><label>${w[8]}</label><input id="memberPassword" type="password" autocomplete="new-password"></div><div><label>${w[9]}</label><select id="memberRole">${roles('manager')}</select></div><div><label>${w[10]}</label><select id="memberLanguage">${languageOptions(lang)}</select></div></div><div class="form-actions"><button id="addMember">${w[11]}</button></div><h2>${w[16]}</h2><div id="teamAudit"></div></div><p id="teamError" role="alert"></p>`;$('app').append(panel);function roles(v){return ['manager','estimator','worker'].map((r,i)=>`<option value="${r}" ${r===v?'selected':''}>${w[19+i]}</option>`).join('')}
function fail(){if(panel.isConnected)$('teamError').textContent=w[18]}
async function refresh(){try{const [companies,members,audit]=await Promise.all([teamApi('companies'),ownerProfile.teamEnabled?teamApi('members'):Promise.resolve([]),ownerProfile.teamEnabled?teamApi('audit'):Promise.resolve([])]);if(!panel.isConnected)return;$('teamCompanies').innerHTML=companies.filter(c=>c.id!==ownerProfile.companyId).map(c=>`<p>${esc(c.name)} <button data-switch="${esc(c.id)}">${w[4]}</button></p>`).join('');panel.querySelectorAll('[data-switch]').forEach(b=>b.onclick=async()=>{if(!confirm(w[23]))return;try{await teamApi('switch',{id:b.dataset.switch});location.replace('/')}catch{fail()}});$('teamMembers').innerHTML=members.map(m=>`<div class="panel" data-member="${esc(m.id)}"><b>${esc(m.name)}</b><p>${esc(m.email)}</p><label>${w[9]}</label><select data-role>${roles(m.role)}</select><label><input type="checkbox" data-active ${m.active?'checked':''}> ${w[12]}</label><label>${teamText().assigned}</label>${projectChoices(m.projects)}<label>${w[14]}</label><input data-password type="password" autocomplete="new-password"><div class="form-actions"><button data-save>${w[15]}</button></div></div>`).join('');panel.querySelectorAll('[data-member]').forEach(el=>el.querySelector('[data-save]').onclick=async()=>{try{await teamApi('members/'+el.dataset.member,{role:el.querySelector('[data-role]').value,active:el.querySelector('[data-active]').checked,projects:Array.from(el.querySelectorAll('[data-project-choice]:checked'),x=>x.value),password:el.querySelector('[data-password]').value});await refresh()}catch{fail()}});$('teamAudit').innerHTML=audit.map(a=>`<p>${esc(a.date)} · ${esc(a.action)} · ${esc(a.actor)}</p>`).join('')}catch{fail()}}
$('openCompanyForm').onclick=()=>{
 const dialog=foxDialog(addCompany,`<p class="muted">${companyHint}</p>
  <form id="newCompanyForm">
   <label for="newCompanyName">${w[2]}</label>
   <input id="newCompanyName" required maxlength="180">
   <p id="newCompanyError" role="alert" hidden></p>
  </form>`,w[3],null,false,{form:'newCompanyForm',focusTitle:true});
 const form=$('newCompanyForm'),confirm=$('foxConfirm'),error=$('newCompanyError');
 form.onsubmit=async event=>{
  event.preventDefault();
  const name=$('newCompanyName').value.trim();
  if(confirm.disabled)return;
  if(!name){error.hidden=false;error.textContent=w[18];return;}
  confirm.disabled=true;
  error.hidden=true;
  try{
   await teamApi('companies',{name});quickCompanies=null;refreshCompanySwitcher();
   if(dialog.open)dialog.close();
   await refresh();
  }catch{
   error.hidden=false;
   error.textContent=w[18];
   confirm.disabled=false;
  }
 };
};
$('addMember').onclick=async()=>{try{await teamApi('members',{name:$('memberName').value,email:$('memberEmail').value,password:$('memberPassword').value,role:$('memberRole').value,language:$('memberLanguage').value});for(const k of ['memberName','memberEmail','memberPassword'])$(k).value='';await refresh()}catch{fail()}};refresh()};

function teamText(){return ({en:{assigned:'Assigned projects',none:'No projects yet. Create a project first.',team:'Team',empty:'No employees yet. Add a member in company settings.',save:'Save assignments',saved:'Assignments saved',error:'Could not save assignments. Reload and try again.',loading:'Loading…'},ru:{assigned:'Назначенные проекты',none:'Проектов пока нет. Сначала создайте проект.',team:'Команда',empty:'Сотрудников пока нет. Добавьте сотрудника в настройках компании.',save:'Сохранить назначения',saved:'Назначения сохранены',error:'Не удалось сохранить назначения. Обновите страницу.',loading:'Загрузка…'},es:{assigned:'Proyectos asignados',none:'No hay proyectos. Cree un proyecto primero.',team:'Equipo',empty:'No hay empleados. Agregue un miembro en configuración.',save:'Guardar asignaciones',saved:'Asignaciones guardadas',error:'No se pudieron guardar. Recargue la página.',loading:'Cargando…'}})[lang]||{} }
function projectChoices(ids){return `<div class="assignment-list">${(db.projects||[]).map(p=>`<label class="assignment-option"><input type="checkbox" data-project-choice value="${esc(p.id)}" ${ids.includes(String(p.id))?'checked':''}><span>${esc(p.name||p.title||'')}<small>${esc(p.address||'')}</small></span></label>`).join('')||`<p class="muted">${teamText().none}</p>`}</div>`}
async function renderProjectTeam(pid){const w=teamText(), panel=$('projectTeamPanel');if(!panel)return;panel.textContent=w.loading;try{const members=await teamApi('members');if(!panel.isConnected||activeProject!==pid)return;panel.innerHTML=`<h3>${w.team}</h3><div class="assignment-list">${members.map(m=>`<label class="assignment-option"><input type="checkbox" data-staff-choice value="${esc(m.id)}" ${m.projects.includes(String(pid))?'checked':''}><span>${esc(m.name)}<small>${esc(m.email)} · ${esc(m.role)}${m.active?'':' · inactive'}</small></span></label>`).join('')||`<p>${w.empty}</p>`}</div>${members.length?`<button id="saveProjectTeam">${w.save}</button>`:''}<p id="projectTeamResult" role="status"></p>`;const button=panel.querySelector('#saveProjectTeam');if(button)button.onclick=async()=>{button.disabled=true;try{await teamApi('project-assignments',{projectId:String(pid),members:Array.from(panel.querySelectorAll('[data-staff-choice]:checked'),x=>x.value)});panel.querySelector('#projectTeamResult').textContent=w.saved}catch{panel.querySelector('#projectTeamResult').textContent=w.error}finally{button.disabled=false}}}catch{if(panel.isConnected)panel.textContent=w.error}}

// Persistent workspace selector, accessible from every page (including mobile).
let quickCompanies=null, quickCompanyLoading=false;
function quickCompanyLabel(){
 return ({en:'Switch company',ru:'Сменить компанию',es:'Cambiar de empresa'})[lang]||'Switch company';
}
async function refreshCompanySwitcher(){
 const host=document.getElementById('companyQuickSwitch');
 if(!host)return;
 if(!quickCompanies){
  if(quickCompanyLoading)return;
  quickCompanyLoading=true;
  try{quickCompanies=await teamApi('companies');}catch{ return; }finally{quickCompanyLoading=false;}
 }
 if(quickCompanies.length<2){host.hidden=true;return;}
 const label=quickCompanyLabel();
 host.hidden=false;
 host.innerHTML=`<button id="quickCompanyButton" type="button" aria-haspopup="dialog" aria-label="${esc(label)}" title="${esc(label+': '+company().name)}"><svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21h18M5 21V4h10v17M15 10h4v11M8 7h4M8 11h4M8 15h4M9 21v-3h2v3"/></svg></button>`;
 host.querySelector('button').onclick=openQuickCompanyDialog;
}
function openQuickCompanyDialog(){
 if(!quickCompanies||quickCompanies.length<2)return;
 const w=teamWords[lang]||teamWords.en;
 const active=ownerProfile.companyId;
 const label=quickCompanyLabel();
 const dlg=foxDialog(label,`<form id="quickCompanyForm">
  <p class="muted">${esc(w[22])}: <strong>${esc(company().name)}</strong></p>
  <label for="quickCompany">${esc(label)}</label>
  <select id="quickCompany" required>${quickCompanies.map(c=>`<option value="${esc(c.id)}" ${c.id===active?'selected':''}>${esc(c.id===active?company().name:c.name)}</option>`).join('')}</select>
  <p class="muted">${esc(w[23])}</p>
  <p id="quickCompanyError" role="alert" hidden></p>
 </form>`,w[4],null,false,{form:'quickCompanyForm',focusTitle:true});
 const select=$('quickCompany'),confirmButton=$('foxConfirm'),error=$('quickCompanyError');
 $('quickCompanyForm').onsubmit=async event=>{
  event.preventDefault();
  if(confirmButton.disabled)return;
  const id=select.value;
  if(id===active){dlg.close();return;}
  if(!quickCompanies.some(c=>c.id===id))return;
  confirmButton.disabled=true;select.disabled=true;error.hidden=true;
  try{await teamApi('switch',{id});location.replace('/');}
  catch{confirmButton.disabled=false;select.disabled=false;error.hidden=false;error.textContent=w[18];}
 };
}
