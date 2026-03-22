"""
Focus.request — Клиент системы управления заявками GLPI

Copyright 2026 kir7177 <kir7177@inbox.ru>

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

TRADEMARK NOTICE:
"Focus.request" and related logos are trademarks of kir7177.
Unauthorized use of the name or logos is prohibited.
"""

import os
import pwd
import subprocess
import logging
from config import Config

logger = logging.getLogger(__name__)

def get_current_username():
    """Получение имени текущего пользователя системы"""
    try:
        # Попытка через os.getlogin()
        return os.getlogin()
    except:
        pass
    
    try:
        # Попытка через pwd
        return pwd.getpwuid(os.getuid()).pw_name
    except:
        pass
    
    # Fallback через окружение
    return os.environ.get('USER', os.environ.get('USERNAME', ''))

def send_system_notification(title, message, urgency='normal'):
    """
    Отправка системного уведомления с несколькими методами (резервными)
    Порядок: 1) notify-send → 2) PyQt5 → 3) лог
    """
    import subprocess
    import logging
    from pathlib import Path
    
    logger = logging.getLogger(__name__)
    
    # Метод 1: notify-send (Linux standard)
    try:
        cmd = ['notify-send', '-u', urgency, '-a', 'ServiceDesk Client', 
               '-t', '5000', title, message]
        result = subprocess.run(cmd, capture_output=True, timeout=3)
        if result.returncode == 0:
            logger.debug(f"Уведомление отправлено через notify-send: {title}")
            return True
    except FileNotFoundError:
        logger.debug("notify-send не найден, пробуем резервный метод")
    except Exception as e:
        logger.debug(f"notify-send ошибка: {e}")
    
    # Метод 2: Попытка через PyQt5 (если приложение запущено)
    try:
        from PyQt5.QtWidgets import QSystemTrayIcon
        from PyQt5.QtGui import QIcon
        from config import Config
        
        config = Config()
        icon_path = Path(__file__).parent / 'icons' / 'icon.png'
        
        # Создаём временный QSystemTrayIcon для уведомления
        # (работает только если QApplication уже запущен)
        from PyQt5.QtWidgets import QApplication
        if QApplication.instance():
            tray = QSystemTrayIcon(QIcon(str(icon_path) if icon_path.exists() else QIcon()))
            tray.showMessage(title, message, QSystemTrayIcon.Information, 5000)
            logger.debug("Уведомление отправлено через PyQt5")
            return True
    except Exception as e:
        logger.debug(f"PyQt5 notification ошибка: {e}")
    
    # Метод 3: Запись в лог + вывод в терминал
    logger.info(f"🔔 УВЕДОМЛЕНИЕ: {title} — {message}")
    print(f"\n🔔 {title}: {message}\n", flush=True)
    
    return False

def validate_credentials(username, password, domain):
    """Базовая валидация учётных данных (локальная)"""
    if not username or not password:
        return False, "Логин и пароль обязательны"
    
    if domain and '@' not in username:
        username = f"{username}@{domain}"
    
    return True, username