# 🎫 Focus.request

> Клиент системы управления заявками GLPI.
> Предназначен для пользователей, которые через данный клиент могут отправлять заявки в службу ИТ и просматривать статус уже отправленных заявок.

![Version](https://img.shields.io/badge/version-2.1-blue)
![Python](https://img.shields.io/badge/python-3.8+-green)
![License](https://img.shields.io/badge/license-Apache--2.0-orange)
![Platform](https://img.shields.io/badge/platform-ALT%20Linux-lightgrey)

---

## ✨ Возможности

- 🔐 **Мульти-аутентификация**: LDAP/FreeIPA или локальная учётка GLPI
- 📋 **Управление заявками**: создание, просмотр, фильтрация, сортировка
- 🔔 **Уведомления**: системные уведомления об изменениях заявок
- 🗂️ **Пагинация и поиск**: удобная навигация по списку заявок
- 🖥️ **Системный трей**: работа в фоновом режиме

---

## 🖼️ Скриншоты

### Страница авторизации
![Auth](docs/screenshots/auth.png)

### Список заявок
![Tickets](docs/screenshots/tickets.png)

### Создание заявки
![Create](docs/screenshots/create.png)

---

## 🚀 Установка

### 🔹 Вариант 1: Локальная установка (для текущего пользователя)

```bash
# 1. Клонируйте репозиторий
git clone https://github.com/kir7177/focus-r.git
cd focus-r/2.1

# 2. Запустите установщик
./install.sh

# 3. Запустите приложение
python3 main.py
```
### 🔹 Вариант 2: Системная установка (для всех пользователей)
```bash
# 1. Клонируйте репозиторий
git clone https://github.com/kir7177/focus-r.git
cd focus-r/2.1

# 2. Запустите установщик с флагом --system (требует root)
sudo ./install.sh --system

# 3. Запустите приложение:
#    • Через меню: Меню → Офис → Focus.request
```
### 🔹 Вариант 3: Ручная установка
```bash
# 1. Установите зависимости
sudo apt-get install python3 python3-PyQt5 python3-requests python3-Pillow libnotify xdg-utils

# 2. Скопируйте файлы
sudo mkdir -p /opt/focus-r
sudo cp -r * /opt/focus-r/
sudo chown -R root:users /opt/focus-r
sudo chmod 755 /opt/focus-r /opt/focus-r/main.py
sudo chmod 644 /opt/focus-r/*.py
sudo chmod 640 /opt/focus-r/settings.conf
sudo chmod 666 /opt/focus-r/servicedesk.log

# 3. Создайте ярлык (опционально)
sudo cp /opt/focus-r/packaging/focus-r.desktop /usr/share/applications/
sudo update-desktop-database

# 4. Запустите
python3 /opt/focus-r/main.py
```
## ⚙️ Настройка
### 🔹 Файл конфигурации: settings.conf
```ini
[glpi]
# URL вашего GLPI сервера
url = http://192.168.100.33/glpi
# App-Token из GLPI (Настройка → Общие → API)
app_token = ВАШ_АПП_ТОКЕН_ЗДЕСЬ
# Проверка SSL-сертификата (false для самоподписанных)
verify_ssl = false

[auth]
# Доступные методы: ldap,local
methods = ldap,local
# Метод по умолчанию
default_method = ldap
# Разрешить переключение метода
allow_switch = true
# Запоминать последний выбор
remember_choice = true

[ldap]
# Домен FreeIPA/LDAP
domain = sanlesnoe.lan
# Серверы (через запятую)
servers = 192.168.100.140,192.168.100.141
# Base DN для поиска
base_dn = dc=sanlesnoe,dc=lan
# Авто-подстановка логина из системы
auto_login_username = true

[local]
# Разрешить локальную аутентификацию GLPI
enabled = true

[ui]
# Сворачивать в трей при закрытии
minimize_to_tray = true
# Интервал проверки новых заявок (секунды)
check_interval = 60
# Размер окна
window_width = 900
window_height = 600

[notifications]
# Включить системные уведомления
enabled = true
# Звуковое уведомление
sound = false

[cache]
# Кэширование сессии
enabled = true
# Путь к кэшу
path = ~/.servicedesk
# Время жизни сессии (секунды)
session_ttl = 3600
```
## Как получить App-Token в GLPI
 - Войдите в GLPI как администратор
 - Перейдите: Настройка → Общие → API
 - Включите Включить внешний API (REST)
 - Нажмите Добавить в разделе "Клиенты API"
 - Заполните:
 - Название: Focus.request
 - App-Token: скопируйте сгенерированный токен
 - Сохраните и вставьте токен в settings.conf

## 🗑️ Удаление

### 🔹 Локальная установка

```bash
cd /path/to/focus-r/2.1
./uninstall.sh
```
### 🔹 Системная установка

```bash
sudo /opt/focus-r/uninstall.sh
```
### 🔹 Ручное удаление

```bash
sudo rm -rf /opt/focus-r
sudo rm -f /usr/share/applications/focus-r.desktop
sudo rm -f /usr/share/icons/hicolor/64x64/apps/focus-r.png
sudo rm -f /usr/bin/focus-r
sudo update-desktop-database
```
## 📁 Структура проекта
```bash
focus-r/
├── README.md                 # Этот файл
├── LICENSE                   # Лицензия Apache 2.0
├── TRADEMARK.md             # Политика товарных знаков
├── NOTICE                   # Уведомление об авторских правах
├── install.sh               # Скрипт установки
├── uninstall.sh             # Скрипт удаления
├── main.py                  # Точка входа
├── config.py                # Загрузчик конфигурации
├── notifications.py         # Системные уведомления
├── tray.py                  # Менеджер системного трея
├── glpi_api.py              # Клиент GLPI API
├── settings.conf            # Файл настроек (не коммитить!)
├── servicedesk.log          # Лог файл (не коммитить!)
├── requirements.txt         # Python зависимости
├── auth/
│   ├── __init__.py
│   ├── base.py              # Базовый класс AuthProvider
│   ├── ldap_auth.py         # LDAP аутентификация
│   ├── local_auth.py        # Локальная аутентификация
│   └── manager.py           # Менеджер провайдеров
├── ui/
│   ├── __init__.py
│   ├── footer.py            # Футер с брендингом
│   ├── auth_dialog.py       # Диалог авторизации
│   ├── main_window.py       # Главное окно
│   ├── ticket_list.py       # Список заявок
│   └── ticket_form.py       # Форма создания
├── icons/
│   ├── logo.png             # Логотип (опционально)
│   ├── tray.png             # Иконка в трее
│   └── tray_attention.png   # Иконка с уведомлениями
└── docs/
    └── screenshots/         # Скриншоты для README
```

## 🐛 Устранение неполадок
```bash
# Проверьте зависимости
python3 -c "import PyQt5, requests, PIL"

# Если ошибка — установите пакеты:
sudo apt-get install python3-PyQt5 python3-requests python3-Pillow

# Проверьте права на лог-файл
ls -la /opt/focus-r/servicedesk.log
# Должно быть: -rw-rw-r-- (664) или -rw-rw-rw- (666)

# Проверьте подключение к GLPI
curl -I http://ВАШ_IP/glpi/apirest.php

# Проверьте App-Token
grep app_token /opt/focus-r/settings.conf

# Включите отладку в settings.conf:
# [debug]
# level = DEBUG
```
