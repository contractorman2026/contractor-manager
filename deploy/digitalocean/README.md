# Закрытая бета Contractor Manager на DigitalOcean

Стенд рассчитан на DigitalOcean Basic с Ubuntu 24.04 LTS. Веб-версия использует один процесс Python, SQLite и отдельную папку для подписанных файлов. Адрес стенда — `beta.foxfixremodel.com`.

## Календари перед публикацией

При подготовке к выгрузке на сервер напомнить владельцу о работе календарей без включённого Mac.

- [ ] Реализовать подключение Google Calendar через OAuth 2.0 и Google Calendar API с серверной синхронизацией.
- [ ] Настроить защищённое подключение iCloud через существующий серверный модуль CalDAV.
- [ ] С выключенным Mac проверить из браузеров Windows и Android подключение, создание календаря и двустороннюю синхронизацию тестовых встреч. Проверить, что у компании может быть только один активный календарь.
- [ ] Обновить подсказки «Как подключить» на плитках Apple Calendar и Google Calendar на русском, английском и испанском. В серверной версии описать фактические шаги подключения без Mac и общей сети Wi-Fi. Проверить их на Windows и Android. Сохранить отдельные инструкции для локальной версии.

## Сервер и DNS

1. Создать Droplet с входом по SSH-ключу. Использовать [первоначальную настройку DigitalOcean](https://docs.digitalocean.com/products/droplets/getting-started/recommended-droplet-setup/). Разрешить SSH для администрирования, TCP 80 и 443 для Caddy. FastAPI слушает только `127.0.0.1:8765`.
2. Направить DNS-запись типа A для `beta.foxfixremodel.com` на IPv4 Droplet.
3. Установить Caddy 2.8+ из [официального пакета](https://caddyserver.com/docs/install#debian-ubuntu-raspbian) и пакеты Python.

## Приложение

Из чистой копии нужного коммита выгрузить исходники в `/opt/contractor-beta`. Папку исходников и виртуальное окружение может обновлять администратор. Сервису достаточно доступа на чтение к исходникам. Для данных systemd создаст `/var/lib/contractor-beta`.

```sh
sudo apt-get update
sudo apt-get install -y python3 python3-venv
sudo useradd --system --user-group --home-dir /var/lib/contractor-beta --shell /usr/sbin/nologin contractor-beta
cd /opt/contractor-beta
sudo python3 -m venv .venv
sudo .venv/bin/python -m pip install -r requirements-cloud.txt
```

Создать файл `/etc/contractor-beta.env` с правами `0600` и значением `FOXF_FIX_PUBLIC_ORIGIN=https://beta.foxfixremodel.com`. Если на бете проверяется iCloud, добавить `FOXF_FIX_ICLOUD_KEY` с постоянным ключом Fernet. Ключ хранится в секретах сервера. Он нужен для восстановления существующих подключений iCloud.

Для каждого приглашённого создать имя доступа и отдельный пароль. Команда `caddy hash-password` с интерактивным вводом выводит хеш. Внести по одной строке в `/etc/caddy/contractor-beta-users.caddy` в формате `имя хеш`. Файл должен читаться службой Caddy. Для отзыва доступа убрать строку и перезагрузить конфигурацию Caddy. После прохождения этого окна каждый тестировщик создаёт свой аккаунт в Contractor Manager.

На отдельном Droplet установить конфигурацию и запустить службы.

```sh
sudo install -m 0644 deploy/digitalocean/contractor-beta.service /etc/systemd/system/contractor-beta.service
sudo install -m 0644 deploy/digitalocean/Caddyfile /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl daemon-reload
sudo systemctl enable --now contractor-beta
sudo systemctl reload caddy
```

## Проверка перед выдачей доступа

- Без приглашения HTTPS запрашивает пароль. После входа каждый из двух тестовых владельцев видит только свою компанию.
- С ноутбука и телефона создать проект, смету, счёт и оплату. Скачать и отправить PDF.
- Проверить доступ после перезапуска сервиса. Если включён iCloud, проверить подключение на отдельном тестовом календаре.
- Проверить резервную копию с помощью `python -m tools.backup_private_data /var/lib/contractor-beta/foxfix.db <существующий_закрытый_каталог>`. Запускать из каталога исходников с правами на чтение базы и подписанных файлов. Сохранить копию вне Droplet и проверить её на отдельной установке. Хранить ключ iCloud отдельно от архива.
