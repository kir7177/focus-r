#!/bin/bash
# uninstall.sh — Удаление Клиента Focus.request
set -e

APP_NAME="Focus.request"
SYSTEM_APP_DIR="/opt/focus-r"
DESKTOP_FILE="/usr/share/applications/focus-r.desktop"
LOCAL_DESKTOP_FILE="$HOME/.local/share/applications/focus-r.desktop"

# Цвета
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}🗑️  $APP_NAME Uninstaller${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Проверка root для системного удаления
if [ -d "$SYSTEM_APP_DIR" ]; then
    if [ "$EUID" -ne 0 ]; then 
        echo -e "${RED}❌ Требуется root для удаления системной версии${NC}"
        echo "Используйте: sudo $0"
        exit 1
    fi
    
    echo -e "${YELLOW}⚠️  Будет удалена СИСТЕМНАЯ версия:${NC}"
    echo "   Путь: $SYSTEM_APP_DIR"
    echo "   Ярлык: $DESKTOP_FILE"
    echo ""
    
    # Подтверждение
    read -p "Продолжить удаление? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Отменено"
        exit 0
    fi
    
    # Удаление файлов
    echo "🗑️  Удаление $SYSTEM_APP_DIR..."
    rm -rf "$SYSTEM_APP_DIR"
    echo -e "${GREEN}✅ Папка удалена${NC}"
    
    # Удаление ярлыка
    if [ -f "$DESKTOP_FILE" ]; then
        echo "🗑️  Удаление ярлыка $DESKTOP_FILE..."
        rm -f "$DESKTOP_FILE"
        echo -e "${GREEN}✅ Ярлык удалён${NC}"
    fi
    
    # Обновление базы меню
    if command -v update-desktop-database &> /dev/null; then
        echo "🔄 Обновление базы меню..."
        update-desktop-database /usr/share/applications 2>/dev/null || true
    fi
    
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}✅ Focus.request полностью удалён${NC}"
    echo -e "${GREEN}========================================${NC}"
    
else
    # Локальная установка
    echo -e "${YELLOW}⚠️  Будет удалена ЛОКАЛЬНАЯ версия:${NC}"
    echo "   Ярлык: $LOCAL_DESKTOP_FILE"
    echo ""
    
    # Подтверждение
    read -p "Продолжить удаление? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Отменено"
        exit 0
    fi
    
    # Удаление ярлыка
    if [ -f "$LOCAL_DESKTOP_FILE" ]; then
        echo "🗑️  Удаление ярлыка $LOCAL_DESKTOP_FILE..."
        rm -f "$LOCAL_DESKTOP_FILE"
        echo -e "${GREEN}✅ Ярлык удалён${NC}"
    fi
    
    # Обновление базы меню
    if command -v update-desktop-database &> /dev/null; then
        echo "🔄 Обновление базы меню..."
        update-desktop-database ~/.local/share/applications 2>/dev/null || true
    fi
    
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}✅ Ярлык Focus.request удалён${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo "💡 Файлы приложения остались в папке."
    echo "   Удалите их вручную если нужно."
fi