function addAccountSettings(){
 const w={
  en:['Owner account','Export account','Delete account','This removes your login and all companies for which you are the only owner, including signed files. Existing backups are retained.','Email','Current password','Cancel','Download failed.','Check the email and password.'],
  es:['Cuenta de propietario','Exportar cuenta','Eliminar cuenta','Se eliminarán su acceso y todas las empresas de las que sea el único propietario, incluidos los archivos firmados. Las copias de seguridad existentes se conservan.','Correo electrónico','Contraseña actual','Cancelar','No se pudo descargar.','Revise el correo y la contraseña.'],
  ru:['Аккаунт владельца','Скачать данные аккаунта','Удалить аккаунт','Будут удалены ваш вход и все компании, где вы единственный владелец, включая подписанные файлы. Ранее созданные резервные копии сохранятся.','Эл. почта','Текущий пароль','Отмена','Не удалось скачать данные.','Проверьте адрес и пароль.']
 }[lang];
 const headers={'X-FoxFix':'local','X-Company-Id':ownerProfile.companyId};
 const panel=document.createElement('section');panel.className='panel';
 panel.innerHTML=`<h2>${w[0]}</h2><div class="form-actions"><button type="button" class="danger delete-control" aria-label="${esc(w[2])}" data-delete>${deleteControlContent(w[2])}</button></div>`;
 $('app').append(panel);
 addEmailSettings(panel,headers);
 const backupPanel=document.createElement('section');
 backupPanel.className='panel';
 backupPanel.innerHTML=`<h2>${t('Local data & backup')}</h2>
  <p>${t('Data is stored in SQLite on this Mac. Export a backup regularly.')}</p>
  <div class="form-actions"><button type="button" data-export>${w[1]}</button></div>
  <p role="status" hidden></p>`;
 panel.before(backupPanel);
 const exportStatus=backupPanel.querySelector('[role=status]');
 backupPanel.querySelector('[data-export]').onclick=async e=>{
  const button=e.currentTarget;button.disabled=true;
  exportStatus.hidden=true;
  try{
   const response=await fetch('/api/v1/account/export',{headers});
   if(!response.ok)throw Error();
   downloadPDF(new File([await response.blob()],'contractor-account.zip',{type:'application/zip'}));
  }catch{exportStatus.hidden=false;exportStatus.textContent=w[7]}finally{button.disabled=false}
 };
 panel.querySelector('[data-delete]').onclick=()=>{
  foxDialog(w[2],'<p>'+w[3]+'</p><label>'+w[4]+'<input id="deleteAccountEmail" type="email"></label><label>'+w[5]+'<input id="deleteAccountPassword" type="password" autocomplete="current-password"></label><p role="alert" id="deleteAccountError"></p>',w[2],()=>{
   const button=$('foxConfirm');button.disabled=true;
   fetch('/api/v1/account/delete',{method:'POST',headers:{...headers,'Content-Type':'application/json'},
    body:JSON.stringify({confirmEmail:$('deleteAccountEmail').value,password:$('deleteAccountPassword').value})})
    .then(r=>{if(!r.ok)throw Error();location.replace('/')})
    .catch(()=>{if($('deleteAccountError'))$('deleteAccountError').textContent=w[8];button.disabled=false});
   return false;
  },true);
 };
}

async function addEmailSettings(panel, headers){
 const w={
  en:['Email verification','Verified','Verify email','Change email','New email','Current password','Request code','Enter the confirmation code','Confirm','The code has been sent.','Check your details or request a new code.'],
  ru:['Подтверждение адреса','Адрес подтверждён','Подтвердить адрес','Сменить адрес','Новый адрес','Текущий пароль','Запросить код','Введите код подтверждения','Подтвердить','Код отправлен.','Проверьте данные или запросите новый код.'],
  es:['Verificación del correo','Correo verificado','Verificar correo','Cambiar correo','Nuevo correo','Contraseña actual','Solicitar código','Introduzca el código de confirmación','Confirmar','Código enviado.','Revise los datos o solicite otro código.']
 }[lang];
 const url='/api/v1/account/email-verification';
 const submit=async(path,body)=>{
  const response=await fetch(url+path,{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!response.ok)throw Error();
 };
 try{
  const response=await fetch(url,{headers});if(!response.ok)return;
  const state=await response.json();
  if(!panel.isConnected || !state.deliveryAvailable)return;
  const box=document.createElement('div');panel.append(box);
  box.innerHTML='<h3>'+w[0]+'</h3><p></p><div class="form-actions"><button data-verify>'+w[2]+'</button><button data-change>'+w[3]+'</button></div><div data-fields></div>';
  box.querySelector('p').textContent=state.email+(state.verified?' · '+w[1]:'');
  box.querySelector('[data-verify]').hidden=state.verified;
  const fields=box.querySelector('[data-fields]');
  function form(change){
   fields.innerHTML=(change?'<label>'+w[4]+'<input type="email" data-email></label><label>'+w[5]+'<input type="password" data-password autocomplete="current-password"></label>':'')+
    '<div class="form-actions"><button data-request>'+w[6]+'</button></div><label>'+w[7]+'<input data-code autocomplete="one-time-code"></label><button data-confirm>'+w[8]+'</button><p role="status"></p>';
   const status=fields.querySelector('[role=status]');
   fields.querySelector('[data-request]').onclick=async e=>{
    const button=e.currentTarget;button.disabled=true;
    try{
     await submit(change?'/change':'/request',change?{email:fields.querySelector('[data-email]').value,password:fields.querySelector('[data-password]').value}:{});
     if(change)fields.querySelector('[data-password]').value='';status.textContent=w[9];
    }catch{status.textContent=w[10]}finally{button.disabled=false}
   };
   fields.querySelector('[data-confirm]').onclick=async e=>{
    const button=e.currentTarget;button.disabled=true;
    try{await submit(change?'/change/confirm':'/confirm',{token:fields.querySelector('[data-code]').value.trim()});location.reload()}
    catch{status.textContent=w[10];button.disabled=false}
   };
  }
  box.querySelector('[data-verify]').onclick=()=>form(false);
  box.querySelector('[data-change]').onclick=()=>form(true);
 }catch{return}
}
