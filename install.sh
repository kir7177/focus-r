#!/bin/bash
# install.sh — Установка Клиента Focus.request
# Поддерживает: локальную установку и системную (/opt/focus-r)
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="Focus.request"
SYSTEM_APP_DIR="/opt/focus-r"
DESKTOP_FILE_NAME="focus-r.desktop"
LOG_FILE="$SCRIPT_DIR/install.log"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    local level="$1"; shift
    local msg="$*"
    local ts=$(date '+%Y-%m-%d %H:%M:%S')
    
    case $level in
        ERROR) echo -e "${RED}[❌ ERROR]${NC} $msg" >&2 ;;
        WARN)  echo -e "${YELLOW}[⚠️  WARN]${NC} $msg" ;;
        OK)    echo -e "${GREEN}[✅ OK]${NC} $msg" ;;
        INFO)  echo -e "${BLUE}[ℹ️  INFO]${NC} $msg" ;;
        *)     echo "[$level] $msg" ;;
    esac
    
    echo "[$ts] [$level] $msg" >> "$LOG_FILE"
}

# Заголовок
{
    echo "========================================"
    echo "🚀 $APP_NAME Installer"
    echo "📅 $(date)"
    echo "👤 $(whoami) | 🖥 $(hostname) | 🐍 $(python3 --version 2>&1)"
    echo "========================================"
} | tee "$LOG_FILE"

log "INFO" "Лог: $LOG_FILE"

# Проверка аргументов
INSTALL_MODE="local"  # local или system
while [[ $# -gt 0 ]]; do
    case $1 in
        --system)
            INSTALL_MODE="system"
            shift
            ;;
        --help)
            echo "Использование: $0 [--system]"
            echo "  --system  Установить системно в /opt/focus-r (требует root)"
            echo "  (без флага) Локальная установка в текущую папку"
            exit 0
            ;;
        *)
            log "ERROR" "Неизвестный аргумент: $1"
            exit 1
            ;;
    esac
done

# Определение дистрибутива
if [ -f /etc/altlinux-release ] || grep -qi "ALT" /etc/os-release 2>/dev/null; then
    DISTRO="alt"
    log "OK" "ALT Linux detected"
elif [ -f /etc/astra_version ]; then
    DISTRO="astra"
    log "OK" "AstraLinux detected"
else
    DISTRO="generic"
    log "WARN" "Unknown distro"
fi

# Проверка прав для системной установки
if [ "$INSTALL_MODE" = "system" ]; then
    if [ "$EUID" -ne 0 ]; then 
        log "ERROR" "Системная установка требует root (используйте sudo)"
        exit 1
    fi
    TARGET_DIR="$SYSTEM_APP_DIR"
    log "INFO" "Режим: СИСТЕМНАЯ установка в $TARGET_DIR"
else
    TARGET_DIR="$SCRIPT_DIR"
    log "INFO" "Режим: ЛОКАЛЬНАЯ установка в $TARGET_DIR"
fi

# Установка системных пакетов
log "INFO" "Этап 1/5: Системные зависимости..."

install_packages() {
    local packages="$1"
    if [ "$DISTRO" = "alt" ]; then
        if [ "$EUID" -eq 0 ]; then
            apt-get update -qq 2>/dev/null || true
            apt-get install -y $packages 2>/dev/null || return 1
        else
            sudo apt-get update -qq 2>/dev/null || true
            sudo apt-get install -y $packages 2>/dev/null || return 1
        fi
    else
        if [ "$EUID" -eq 0 ]; then
            apt-get update -qq 2>/dev/null || true
            apt-get install -y $packages 2>/dev/null || return 1
        else
            sudo apt-get update -qq 2>/dev/null || true
            sudo apt-get install -y $packages 2>/dev/null || return 1
        fi
    fi
    return 0
}

if install_packages "python3-pip python3-pyqt5 python3-pil libnotify-bin xdg-utils"; then
    log "OK" "Системные пакеты установлены"
else
    log "WARN" "Не все пакеты установлены (попробуем через pip)"
fi

# Python пакеты
log "INFO" "Этап 2/5: Python пакеты..."
if pip3 install --break-system-packages -r "$SCRIPT_DIR/requirements.txt" 2>/dev/null || \
   pip3 install -r "$SCRIPT_DIR/requirements.txt" 2>/dev/null; then
    log "OK" "Python пакеты установлены"
else
    log "ERROR" "Не удалось установить Python пакеты"
    log "INFO" "Попробуйте вручную: pip3 install PyQt5 requests Pillow"
fi

# Проверка зависимостей
log "INFO" "Этап 3/5: Проверка зависимостей..."
if python3 -c "import PyQt5, requests, PIL, configparser" 2>/dev/null; then
    log "OK" "Все зависимости установлены"
else
    log "ERROR" "Отсутствуют зависимости"
    exit 1
fi

# Копирование файлов (для системной установки)
if [ "$INSTALL_MODE" = "system" ]; then
    log "INFO" "Этап 4/5: Копирование файлов в $TARGET_DIR..."
    
    # Создание папки
    mkdir -p "$TARGET_DIR"
    
    # Копирование всех файлов
    cp -r "$SCRIPT_DIR"/* "$TARGET_DIR/"
    
    # Установка прав
    log "INFO" "Настройка прав доступа..."
    chown -R root:root "$TARGET_DIR"
    
    # Папки
    find "$TARGET_DIR" -type d -exec chmod 755 {} \;
    
    # Python файлы
    find "$TARGET_DIR" -name "*.py" -exec chmod 644 {} \;
    
    # Исполняемые
    chmod 755 "$TARGET_DIR/main.py"
    chmod 755 "$TARGET_DIR/install.sh"
    
    # Конфиг
    chmod 644 "$TARGET_DIR/settings.conf"
    
    # Лог
    touch "$TARGET_DIR/servicedesk.log"
    chmod 666 "$TARGET_DIR/servicedesk.log"
    
    # Иконки
    find "$TARGET_DIR/icons" -type f -exec chmod 644 {} \; 2>/dev/null || true
    
    log "OK" "Файлы скопированы и права настроены"
else
    # Локальная установка - просто настраиваем права
    log "INFO" "Этап 4/5: Настройка прав доступа..."
    chmod 755 "$SCRIPT_DIR/main.py"
    chmod 755 "$SCRIPT_DIR/install.sh"
    chmod 644 "$SCRIPT_DIR/settings.conf" 2>/dev/null || true
    touch "$SCRIPT_DIR/servicedesk.log"
    chmod 666 "$SCRIPT_DIR/servicedesk.log" 2>/dev/null || true
    log "OK" "Права настроены"
fi

# Создание ярлыка
log "INFO" "Этап 5/5: Создание ярлыка в меню..."

if [ "$INSTALL_MODE" = "system" ]; then
    # Системный ярлык для всех пользователей
    DESKTOP_FILE="/usr/share/applications/$DESKTOP_FILE_NAME"
    cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=2.0
Type=Application
Name=Focus.request (Заявки в сервисдеск)
Comment=Система управления заявками GLPI
Exec=/usr/bin/python3 $TARGET_DIR/main.py
Icon=help-about
Terminal=false
Categories=Office;Network;
Keywords=GLPI;ticket;support;IT;
StartupNotify=true
EOF
    chmod 644 "$DESKTOP_FILE"
    log "OK" "Системный ярлык создан: $DESKTOP_FILE"
else
    # Локальный ярлык для текущего пользователя
    mkdir -p ~/.local/share/applications 2>/dev/null
    DESKTOP_FILE="$HOME/.local/share/applications/$DESKTOP_FILE_NAME"
    cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=2.0
Type=Application
Name=Focus.request (Заявки в сервисдеск)
Comment=Система управления заявками GLPI
Exec=/usr/bin/python3 $TARGET_DIR/main.py
Icon=help-about
Terminal=false
Categories=Office;Network;
Keywords=GLPI;ticket;support;IT;
StartupNotify=true
EOF
    chmod 644 "$DESKTOP_FILE"
    log "OK" "Локальный ярлык создан: $DESKTOP_FILE"
fi

# Обновление базы меню
if command -v update-desktop-database &> /dev/null; then
    if [ "$INSTALL_MODE" = "system" ]; then
        update-desktop-database /usr/share/applications 2>/dev/null || true
    else
        update-desktop-database ~/.local/share/applications 2>/dev/null || true
    fi
    log "OK" "База меню обновлена"
fi

# Готово
echo ""
log "OK" "🎉 Установка завершена!"

cat << EOF

📍 Путь к приложению: $TARGET_DIR

🚀 Запуск:
   • Через меню: Меню → Офис → Focus.request
   • Из терминала: python3 $TARGET_DIR/main.py

⚙️  Настройка:
   Отредактируйте: $TARGET_DIR/settings.conf
   (укажите app_token из GLPI)

📄 Лог установки: $LOG_FILE

EOF

if [ "$INSTALL_MODE" = "system" ]; then
    cat << EOF
🔐 Системная установка:
   • Приложение доступно всем пользователям
   • Путь: $SYSTEM_APP_DIR
   • Ярлык: /usr/share/applications/$DESKTOP_FILE_NAME
   
🗑️  Удаление:
   sudo $TARGET_DIR/uninstall.sh

EOF
else
    cat << EOF
💡 Для системной установки (доступно всем пользователям):
   sudo $SCRIPT_DIR/install.sh --system

EOF
fi