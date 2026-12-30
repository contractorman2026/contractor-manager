const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const app = fs.readFileSync(path.join(__dirname, '../frontend/app.js'), 'utf8');
function source(name, end) {
  const start = app.indexOf('function ' + name + '(');
  assert.notEqual(start, -1);
  const stop = app.indexOf(end, start + 1);
  assert.notEqual(stop, -1);
  return app.slice(start, stop);
}
let labels = {};
const context = vm.createContext({
  matchingClients: () => [{c: {id:'test"&',name:'Synthetic',phone:'555-0100'},i:7}],
  t: key => labels[key] || key,
  esc: value => String(value ?? '').replaceAll('&','&amp;').replaceAll('"','&quot;')
});
vm.runInContext(source('clientRows','function renderClientResults(') + source('trashIcon','\n}').concat('\n}'), context);
for (labels of [
  {},
  {'Open client':'Открыть клиента','Edit':'Редактировать','Delete client':'Удалить клиента'},
  {'Open client':'Abrir cliente','Edit':'Editar','Delete client':'Eliminar cliente'}
]) {
  const row = context.clientRows();
  assert.match(row, /class="contact-action-group"/);
  assert.match(row, /class="client-open-button" onclick="openClientAt\(7\)"/);
  assert.match(row, /class="secondary client-action-icon" .*onclick="editClient\(7\)"/);
  assert.match(row, /class="secondary client-action-icon client-delete-button" .*data-id="test&quot;&amp;".*onclick="requestDeleteClient\(this.dataset.id\)"/);
  assert.ok(row.includes('aria-label="' + (labels.Edit || 'Edit') + '"'));
  assert.ok(row.includes('aria-label="' + (labels['Delete client'] || 'Delete client') + '"'));
  assert.equal((row.match(/<button /g) || []).length,3);
}
console.log('Client action markup and translations PASS');
