# Contractor Manager — instructions for Codex

## Правила автономной разработки

- Экономно расходуй токены и доступный лимит.
- Работай только над текущей согласованной задачей. Сохраняй работающий код, пока его изменение не нужно для задачи. Добавляй только запрошенные функции.
- Работай самостоятельно. Привлекай дополнительных агентов только при необходимости и наличии разрешения.
- Проверяй изменённую функцию и затронутые сценарии. Повторяй успешно пройденный тест только по конкретной причине, например после изменения проверяемого кода или для итоговой проверки этапа.
- Если ошибка остаётся после трёх попыток исправления, остановись и кратко сообщи о проблеме.
- По завершении каждого этапа сохрани изменения в локальном Git и кратко опиши результат.
- Начинай следующий этап разработки только после явного разрешения владельца.
- Используй платные дополнительные ресурсы только после согласия владельца.

## Напоминание перед публикацией

Когда владелец начнёт подготовку к выгрузке на сервер, напомни ему о подключении Google Calendar и iCloud без Mac на Windows и Android. Сверь готовность с разделом «Календари перед публикацией» в `deploy/digitalocean/README.md`.

## Product and owner requirements
Continue the existing v0.20.0 project, do not rewrite from scratch. Owner is a US residential remodeling contractor, Fox-Fix Remodel and Repair LLC, Central Pennsylvania. Product is intended for future sale to other contractors. Communicate with owner in Russian. UI supports English, Spanish and Russian; document language separate from UI/client preference. Keep company branding editable. Default focus: solo business owner; team module optional, disabled by default, preserve employee data and enforce server-side restrictions.

## Current architecture
Python 3.10+ / FastAPI / SQLite, browser UI HTML/CSS/JS with a compiled TypeScript workspace module. React/Vite not yet implemented. Existing source is in this folder. Current release v0.20.0 has clients, projects, estimates, invoices and payments, contracts, material expenses, price book, authentication/recovery, company settings, multiple workspaces, optional team module, themes and positive change orders. Existing state API uses whole workspace snapshots with revision checks; SQLite includes JSON payloads and compatibility snapshot. Some translation, legal contract and browser testing gaps remain. Inspect actual code rather than assuming features are complete.

## Safety and compatibility
Production data default: ~/Library/Application Support/Fox-Fix/foxfix.db. Never run development or tests against this file; set FOXF_FIX_DATA to a separate absolute temporary/test folder and use port 8766 or another free port. Never copy real customer data into repository, logs or cloud. No public hosting yet. Preserve existing data and IDs, company isolation, server authorization, signed contracts, payment history, revision checks and backups. Make migration reversible where possible; test on synthetic data. Do not weaken Gatekeeper or signature verification. Existing launcher installs signed ZIP releases; this source bundle is not a signed update. Private signing key intentionally not included. Do not generate a replacement key or claim launcher compatibility without owner-approved release process. Store signing secrets outside source control. Do not commit credentials, databases, recovery keys or real customer data.

## Workflow
Initialize local Git if absent, inspect repository and tests, establish clean baseline, make small changes, run relevant regression and browser tests as described above. Do not claim a test passed unless executed. Explain blockers in Russian. Keep local-only HTTP bound to loopback. Do not deploy or modify the production install without explicit approval. Use existing Python dependencies; install in virtual environment if needed. Typical tests: python -m unittest discover -s tests -v (httpx may be needed); node tests/test_change_orders_js.cjs; node --check frontend/app.js. Read actual README files, prioritizing newer ones when they conflict. Development run: FOXF_FIX_DATA="$PWD/.dev-data" python server.py --port 8766 --no-browser. Open http://127.0.0.1:8766. Use fake data only. Verify environment isolation before running.

## Next requested release v0.21: Expenses & Profit
Add project expenses beyond materials (labor/helpers, subcontractors, rental, disposal, delivery, permits, transport, other). Preserve old material records without double counting. Support add/edit/delete with confirmation, dates, descriptions, amounts, project links, categories. Distinguish accepted contract plus approved change orders, payments received, outstanding contract amount, invoiced unpaid balance, actual costs and cash result. Do not call revenue minus materials net profit. Show projected margin only with clear assumptions; use cent-safe arithmetic and validate server-side. Owner only, three languages; existing invoices/estimates/contracts and PDFs must keep working. Test migration, isolation, totals, duplicate prevention, and UI workflows. Later roadmap: calendar, analytics, construction calculators, leads/marketing, Google Drive, GPT assistant, private cloud and commercial distribution. React migration optional when justified, not a prerequisite for business features.
