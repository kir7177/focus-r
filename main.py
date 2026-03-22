#!/usr/bin/env python3
# main.py — Точка входа (Версия 2.0)
import sys
import logging
from pathlib import Path
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QLocale

from config import Config
from auth import AuthManager
from tray import TrayManager
from ui.main_window import MainWindow

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(Path(__file__).parent / 'servicedesk.log', encoding='utf-8', mode='a'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def main():
    # Проверка настроек
    try:
        config = Config()
    except FileNotFoundError as e:
        print(f"❌ Ошибка: {e}", file=sys.stderr)
        print("Создайте файл settings.conf в папке с приложением")
        return 1
    
    # Создание QApplication
    app = QApplication(sys.argv)
    app.setApplicationName('ServiceDesk Client')
    app.setOrganizationName('SanLesnoe')
    app.setQuitOnLastWindowClosed(False)
    
    locale = QLocale.system().name()
    logger.info(f"Системная локаль: {locale}")
    
    # Менеджер аутентификации
    auth_manager = AuthManager(config)
    logger.info(f"Auth methods: {list(auth_manager.providers.keys())}")
    
    # Менеджер трея
    tray_manager = TrayManager()
    
    # Главное окно
    window = MainWindow(config, auth_manager, tray_manager)
    
    # Обработчики
    def on_logged_in(glpi_client, method):
        logger.info(f"Пользователь авторизован (метод: {method})")
        from notifications import send_system_notification
        send_system_notification('Добро пожаловать!', 'Вы успешно вошли в Клиент СервисДеск')
    
    def on_minimize():
        logger.debug("Окно свёрнуто в трей")
    
    window.logged_in.connect(on_logged_in)
    window.minimize_to_tray.connect(on_minimize)
    
    def on_exit():
        if hasattr(window, 'glpi_client') and window.glpi_client:
            window.glpi_client.kill_session()
        if tray_manager:
            tray_manager.cleanup()
    
    app.aboutToQuit.connect(on_exit)
    
    logger.info("Приложение запущено (Версия 2.0)")
    return app.exec_()

if __name__ == '__main__':
    sys.exit(main())