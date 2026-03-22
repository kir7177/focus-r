# notifications.py — Системные уведомления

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

import subprocess
import logging

logger = logging.getLogger(__name__)

def send_system_notification(title, message, urgency='normal'):
    """
    Отправка системного уведомления
    Порядок: 1) notify-send → 2) лог
    """
    # Метод 1: notify-send (Linux standard)
    try:
        cmd = ['notify-send', '-u', urgency, '-a', 'ServiceDesk Client', 
               '-t', '5000', title, message]
        result = subprocess.run(cmd, capture_output=True, timeout=3)
        if result.returncode == 0:
            logger.debug(f"Уведомление отправлено: {title}")
            return True
    except FileNotFoundError:
        logger.debug("notify-send не найден")
    except Exception as e:
        logger.debug(f"notify-send ошибка: {e}")
    
    # Метод 2: Лог + терминал
    logger.info(f"🔔 УВЕДОМЛЕНИЕ: {title} — {message}")
    print(f"\n🔔 {title}: {message}\n", flush=True)
    
    return False