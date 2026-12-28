# API v1 · локальный предварительный контракт

Первый ресурс — контактные данные клиентов. Базовый путь `/api/v1`. Вход выполняется через существующий `POST /api/auth/login`; браузер использует сессионную cookie. Доступ имеет авторизованный владелец. Для всех ресурсных маршрутов обязательны `X-FoxFix: local` и `X-Company-Id` активной компании. Основное пространство использует значение `legacy`. Область выборки сервер берёт из сессии; заголовок позволяет обнаружить смену компании. Пока действует локальная политика Host/Origin.

| Метод и путь | Результат |
|---|---|
| GET /api/v1/clients | Объект с revision и items. Пустая компания возвращает пустой список |
| POST /api/v1/clients | Создать контакт. Обязателен заголовок Idempotency-Key. Ответ 201 с revision и item |
| GET /api/v1/clients/{id} | Объект с revision и item |
| PATCH /api/v1/clients/{id} | Частичное обновление контакта. Возвращает новую revision и item |

В выдачу входят присутствующие поля id, name, email, phone, address и language. Существующие вложенные расходы и исторические поля сохраняются. Для постраничной выдачи передайте offset ≥ 0 и limit от 1 до 200. nextOffset указывает начало следующей страницы или null. Без limit сохраняется прежняя полная выдача. При изменении revision между страницами перечитайте с начала. Адресуемые ID сравниваются по строковому представлению: числовой 1 и строковый «1» вместе дают 409 при обращении по ID. Обычное создание из веб-формы использует POST v1. Редактирование и одновременная привязка старых документов по имени пока используют snapshot API. При неопределённом результате повторите сохранение в открытой форме: ключ сохраняется до подтверждения.

Для POST передайте revision и name, при необходимости email, phone, address и language. Одной попытке создания присвойте уникальный Idempotency-Key из 1–128 латинских букв, цифр, точек, дефисов или подчёркиваний. При потере ответа повторите то же тело, включая исходную revision, с тем же ключом. Сервер возвращает исходный результат, даже после перезапуска или последующих правок. Другие параметры с занятым ключом дают 409. Ключ действует в пределах компании. Актуальная карточка доступна через GET.

Пример тела PATCH:

```json
{"revision": 7, "phone": "555-0100", "language": "es"}
```

Передайте ревизию из GET и хотя бы одно изменяемое поле. Идентификатор неизменяем. Имя после обрезки пробелов должно содержать 1–300 символов. У email, phone и address предел 1000 символов; пустая строка очищает поле. Язык принимает en, es или ru. Неизвестные ключи и null отклоняются.

- 401 — требуется вход, 403 — отсутствуют права или нарушены локальные проверки запроса.
- 404 — клиент не найден в текущей компании. 409 — смена компании, устаревшая ревизия или неоднозначный исторический ID.
- 422 — поля запроса или итоговый снимок не прошли проверки. 503 при ошибке сохранения — операция не подтверждена.
- При конфликте перечитать ресурс, сравнить правки и отправить согласованный вариант. При потере ответа перечитать состояние до повтора. Повтор PATCH со старой ревизией отклоняется. Для будущих денежных команд потребуется отдельная идемпотентность.

API v1 и браузерный /api/state читают один источник и используют одну транзакционную проверку ревизии. Схема целевого API и порядок подключения остальных ресурсов описаны в [ROADMAP.md](ROADMAP.md).

## Локальный аккаунт и компании

Обе версии API используют одну сессию. Для входа, регистрации, статуса и сброса пароля достаточно X-FoxFix; выход требует действующую сессию. Управление компаниями и настройками требует также X-Company-Id.

- GET /api/v1/auth/status; POST /api/v1/auth/register, /login, /logout, /reset (суффиксы относительно /api/v1/auth).
- POST /api/v1/auth/language и /api/v1/auth/security/{action} используют существующие поля и проверки. Возможные action: key, change, revoke.
- GET и POST /api/v1/companies перечисляют и создают компании локального владельца. POST /api/v1/companies/switch с телом {"id":"…"} переключает сессию. GET и POST /api/v1/settings/modules читают и меняют teamEnabled. Членство привязано к независимому аккаунту. Повторная регистрация с новым адресом создаёт отдельную компанию.

## Проекты, задачи и календарь

Передавайте revision пространства в теле PUT и в query-параметре DELETE. При 409 перечитайте данные. Для новой записи PUT клиент генерирует канонический UUID. Для существующего проекта или задачи допустим исторический ID. Использование того же ID исключает создание второй записи при повторной отправке.

| Маршруты относительно /api/v1 | Поля и поведение |
|---|---|
| GET /projects, GET и PUT /projects/{id} | PUT принимает clientId, name, address, start, end, status, notes. Обязательны клиент и название; необязательные поля получают значения по умолчанию. Даты YYYY-MM-DD или пустая строка. Сохраняются вложенные встречи, задачи и документы. Смена владельца-клиента существующего проекта отклоняется |
| GET /projects/{id}/tasks, PUT и DELETE /projects/{id}/tasks/{taskId} | PUT принимает name и done. Запись ограничена выбранным проектом. Удаление принимает revision |
| GET /appointments, PUT и DELETE /appointments/{uuid} | GET принимает необязательные start и end (Unix-секунды) и выбирает встречи, пересекающие полуоткрытый диапазон. PUT принимает title, address, start, end, done, projectId или null, необязательный timeZone (имя IANA). Перенос в проект сохраняет UUID. DELETE ставит удаление из связанного внешнего календаря в существующую очередь. Для работы внутреннего API разрешения EventKit не требуется |

## Расходы, стоимость и документы

- GET /expenses и GET /reports/actual-costs принимают необязательный projectId. В ответе отчёта totalCents и categoryCents. Суммы расходов выражены в целых центах. Исторические материалы включаются один раз.
- PUT /expenses/{id} принимает revision, clientId, необязательный projectId, положительный целый amountCents, category, date и необязательное description. Категории: materials, labor, subcontractors, rental, disposal, delivery, permits, transport, other. Для новой записи используйте канонический UUID. DELETE /expenses/{id}?revision=… удаляет расход.
- GET /estimates, /contracts, /invoices и /price-book возвращают revision и items. Добавьте /{id} для чтения сохранённой записи. Это исходные данные документов, включая сохранённый снимок подписанного договора. Прежний браузерный путь PDF доступен отдельно. Серверные финансовые команды и приватное файловое хранилище ещё в работе.

## История и регистрация оплат

GET /api/v1/invoices/{invoiceId}/payments возвращает revision, items, invoiceCents, receivedCents и outstandingCents. Для старого оплаченного счёта используется существующий расчёт исторической оплаты. Строки, созданные прежним интерфейсом без идентификатора платежа, возвращают id=null.

PUT /api/v1/invoices/{invoiceId}/payments/{uuid} добавляет оплату к счёту schema=2. Клиент создаёт UUID один раз на платёж и сохраняет его при повторе запроса. Тело содержит revision, целое положительное amountCents, календарную дату date в формате YYYY-MM-DD и method (Cash, Check, Zelle, ACH, Credit Card или Other). Это регистрация полученной суммы. Метод не инициирует банковскую транзакцию.

При совпадении UUID, суммы, даты и способа оплаты возвращается текущая история и баланс, даже если ревизия запроса уже устарела. Изменение реквизитов под тем же UUID или устаревшая ревизия новой команды дают 409. Переплата или некорректная дата дают 422. Запись проводится существующей транзакцией компании и защищается правилами истории. Для старой схемы доступно чтение; до добавления платежа применяется существующая конвертация счёта.

GET /api/v1/estimates/{id}/billing-capacity возвращает revision, estimateCents, billedCents и availableCents. Количества, ставки и наценка рассчитываются точно, итог округляется до цента после сложения. В выставленную сумму включены привязанные счета, в том числе черновики. Старые счета читаются по историческим правилам округления. Остаток ограничен снизу нулём. Ответ описывает текущую ревизию и сам по себе не резервирует сумму.

PUT /api/v1/estimates/{estimateId}/invoices/{uuid} выставляет новый счёт schema=2 по смете с явной привязкой к клиенту. Требуются revision, положительный целый amountCents, issue и due (YYYY-MM-DD). Допустимы type, status (Draft, Sent, Unpaid), description, instructions и documentLanguage. Сервер определяет номер, клиента и остаток сметы. Ответ 201 содержит id, number и revision. Повтор того же запроса с исходным UUID и телом возвращает исходное подтверждение; иной запрос с тем же UUID получает 409. Конфликт ревизии даёт 409, превышение остатка — 422. Сохранение счёта, номера и подтверждения команды атомарно в базе компании.

- `PUT /api/v1/projects/{project_id}/change-orders/{order_id}/invoices/{invoice_uuid}` uses the estimate invoice request and response format. Requires an approved order in the specified project. Draft and issued invoices both reserve the change order amount. A replay returns the original invoice number and revision.

- `PUT /api/v1/invoices/{invoice_uuid}` creates a standalone invoice. Supply the usual invoice fields plus client and project display names. Address, clientId and projectId are optional. Linked records must belong to the active company and the project must belong to the selected client. Retry with the original UUID, revision and payload to recover the issued number.

- `PUT /api/v1/projects/{project_id}/estimates/{estimate_id}/invoices/{invoice_uuid}` issues the estimate invoice in a specified project for the same client. An existing estimate project must match. The command preserves the source estimate and shares its billing limit across projects.

- `GET /api/v1/projects/{pid}/financial-summary` returns the workspace revision and cent-denominated budget, issued invoices, receipts, contract balance, unpaid invoices, unbilled work, actual costs and cash result. Draft invoices are excluded from billed amounts. Signed contracts supersede their accepted estimate. Multiple signed contracts for an estimate set contractConflict.

- `GET /api/v1/projects?includeFinancials=true` adds financials to each project at the response revision, with budgetCents and outstandingContractCents. Invalid historical amounts yield null for the affected summary. The default list contract is unchanged.

- `PATCH /api/v1/invoices/{invoice_id}/notes` accepts revision, description and instructions for a schema-2 invoice. A stale revision returns 409. Success returns the invoice ID and new workspace revision.

- `PATCH /api/v1/invoices/{invoice_id}/terms` accepts revision, amountCents, issue, due, description and instructions. Validates billing limits and payment history and returns the invoice ID and new revision.

- The invoice terms command also accepts changed status, type, documentLanguage and standalone client, clientId, project and address fields. All supplied edits commit at one revision.

- Price-book writes require the active owner and current workspace revision. POST /api/v1/price-book accepts name, unit and integer rateCents. PATCH /api/v1/price-book/rows/{position} changes the supplied fields. DELETE on that row takes revision as a query parameter. Positions are zero-based and scoped to the revision, including legacy rows without IDs. A stale revision returns 409.

- PUT /api/v1/estimates/{estimate_id} takes revision and item. New estimates require a UUID. Updates preserve omitted historical fields, original IDs and previously saved company branding. Returns revision, item and totalCents. Existing invoices reserve estimate capacity.

- POST /api/v1/estimates/preview-totals calculates totalCents and depositCents for supplied draft pricing without saving. Deposit is a percentage of the rounded estimate total, rounded to the nearest cent.

- POST /api/v1/contracts creates a draft with a server-assigned number. PUT /api/v1/contracts/{id} updates an editable contract. Both accept revision and item. POST /api/v1/contracts/{id}/signed-copy accepts revision and the local recording date and records owner confirmation that a signed copy exists. A stale revision or a locked contract returns 409. All writes use the active owner workspace.

- DELETE /api/v1/contracts/{id}?revision={revision} deletes an unsigned contract in the active company. Signed contracts and stale revisions return 409. The response contains the new revision and nextContractSequence.

- DELETE /api/v1/estimates/{id}?revision={revision} deletes a company estimate only if no invoice or contract references it. Returns the new revision. Stale revisions and linked documents return 409.

- DELETE /api/v1/invoices/{id}?revision={revision} deletes an invoice without receipts. A stale revision, recorded payments or historical Paid status returns 409. The response includes revision and nextInvoiceSequence.

- Under /api/v1/projects/{project_id}/change-orders/{order_id}, POST creates a draft using a client UUID, PUT edits Draft or Sent and returns it to Draft, PATCH /status records Sent, Approved (with approvedDate) or Declined, and DELETE takes revision in the query. Writes require the active owner workspace and current revision. The server assigns project-local numbers and protects approved and declined records. Use PUT /invoices/{invoice_uuid} under an approved order to bill it in installments.

## Настройки, команда и привязки проекта

- `GET/PUT /api/v1/settings/company` читает и заменяет редактируемые реквизиты, цвет, растровый логотип и язык документов. `GET/PUT /api/v1/settings/contract-template` обслуживает семь текстовых полей шаблона. Для записи нужен владелец и текущая ревизия. Успешный ответ содержит `item` и `revision`.
- `/api/v1/team/members`, `/team/members/{id}`, `/team/project-assignments` и `/team/audit` используют те же форматы и проверки, что локальный team API. Выключенный модуль возвращает 403 владельцу. Сотрудник получает доступное его роли представление через `GET /api/v1/staff/view` с контекстом своей компании.
- `DELETE /api/v1/projects/{id}?revision=…` удаляет свободный проект. Встречи, документы, расходы или допработы блокируют удаление. Назначения сотрудников удаляются в транзакции записи пространства.
- `PUT /api/v1/projects/{id}/assignments/{kind}/{recordId}` переносит estimate, invoice, contract или expense между проектами клиента. Тело содержит `revision` и целевой `projectId` либо null для снятия привязки. Связь документа со сметой, подписанным договором или допработой защищена.
- При создании или изменении контакта сервер в той же транзакции фиксирует однозначные связи старых смет и счетов с клиентом до изменения имени или адреса.

## Сохранённая PDF-копия подписанного договора

Владелец активной компании может загрузить копию через `PUT /api/v1/contracts/{id}/signed-file?revision=…`. Тело запроса содержит PDF до 20 МиБ с Content-Type application/pdf. При первой загрузке сервер проверяет статус договора и ревизию, затем сохраняет хеш версии и привязку к документу. Повтор тех же байтов возвращает ту же версию. Попытка заменить копию возвращает 409. Через `GET` по тому же пути владелец скачивает сохранённые байты. Для переноса или резервирования файлов нужны и SQLite с метаданными, и каталог PrivateFiles из той же папки данных. Экспорт JSON пространства не содержит PDF.

Для полной локальной копии SQLite и подписанных PDF выполните `python -m tools.backup_private_data /путь/к/foxfix.db /путь/к/каталогу-копий`. Вторая папка должна существовать. Инструмент создаёт в ней отдельный закрытый каталог, проверяет целостность SQLite и содержимое файлов по хешам. Путь готовой копии выводится после проверки. Чтобы восстановиться в отдельную папку, выполните ту же команду с foxfix.db из копии и новым каталогом назначения, затем укажите выведенный путь в FOXF_FIX_DATA. Копия включает локальные учётные записи и документы всех компаний.

Для текущего локального владельца GET /api/v1/account/email-verification возвращает email и verified. POST /request запрашивает подтверждение через настроенный адаптер доставки, POST /confirm принимает JSON с token. Повторную выдачу можно запросить через минуту. В обычной локальной сборке доставка отключена, /request возвращает 503.

Для смены адреса POST /api/v1/account/email-verification/change принимает email и текущий password. Метод /change/confirm принимает одноразовый token из письма на новый адрес. До подтверждения сохраняется прежний логин. После смены пароля ранее выданный токен смены адреса теряет силу.

## Независимые аккаунты на локальном стенде

На экране входа доступна регистрация второй компании с новым адресом. Первый владелец сохраняет историческую компанию и свои членства. Язык, адрес, хеш пароля, отзыв и ключ восстановления принадлежат каждому владельцу отдельно. Контекст компании берётся из сессии. Календарь Mac доступен владельцу локальной установки. Все владельцы могут использовать внутренние встречи.

- GET /api/v1/account/export скачивает ZIP с профилем, пространствами доступных компаний, списком команды и подписанными PDF. В экспорт не входят пароли, ключи восстановления, сессии и настройки подключения системного календаря.
- POST /api/v1/account/delete принимает confirmEmail и password. После подтверждения удаляются учётные данные, членства и активные данные компаний с единственным владельцем, включая файлы. Для компаний с другими владельцами сохраняются данные и их членства. Ранее созданные резервные копии остаются в распоряжении администратора.
- Для проверки почтовых сценариев в изолированной среде предусмотрен флаг --test-mailbox при явном FOXF_FIX_DATA. Код подтверждения попадает в закрытый файл TestMailbox внутри папки тестовых данных. Форма подтверждения и смены адреса отображается при наличии адаптера. Код действует 15 минут. Внешние письма локальный стенд не отправляет.

Для существующей встречи GET /api/v1/appointments/{uuid} возвращает ETag и item.version. Список встреч также включает item.version. Для PUT и DELETE можно передать это значение в If-Match вместо общей ревизии. Изменение или удаление встречи после её чтения приводит к 412. Создание и старые клиенты используют общую ревизию пространства. Версия вычисляется из содержимого встречи и её привязки к проекту.

Браузер запрашивает `GET /api/state?includeAppointmentVersions=true`. В ответе `appointmentVersions` содержит версии по ID встреч из того же снимка. Версии передаются отдельно от данных для сохранения.

PUT /api/v1/appointments/{uuid} принимает необязательный Idempotency-Key в формате UUID. При повторе передавайте тот же ключ, UUID встречи, тело запроса и If-Match, если он использовался. Первая запись и результат команды сохраняются в одной транзакции. Повтор возвращает исходный результат, а использование ключа с изменёнными полями возвращает 409. Для отображения текущего состояния после ответа перечитайте встречу или снимок.

### Состояние Apple Calendar

GET /api/calendar/status сохраняет существующие поля и возвращает `connection`. Для активной настройки сервер выполняет проверку разрешений EventKit и наличия выбранного календаря. Возможные состояния: `connected`, `disconnected`, `reconnect` (разрешение отозвано или выбранный календарь недоступен) и `unavailable` (ошибка адаптера). Отключение сохраняет встречи. Значение `synced` относится к последней успешной синхронизации выбранного календаря.
