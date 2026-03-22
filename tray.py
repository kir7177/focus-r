# tray.py — Менеджер системного трея (Версия 2.0)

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

import logging
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QAction
from PyQt5.QtGui import QIcon, QPixmap, QColor, QPainter, QFont
from PyQt5.QtCore import QObject, pyqtSignal, QTimer
from notifications import send_system_notification
from config import Config

logger = logging.getLogger(__name__)

class TrayManager(QObject):
    show_window_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = Config()
        self.tray_icon = None
        self.has_updates = False
        self._icons_ready = False
        self.icon_normal = None
        self.icon_attention = None
        
        self._create_menu()
        self._setup_tray()
        
        self.check_timer = QTimer()
        self.check_timer.timeout.connect(self._on_check_timeout)
        if self.config.check_interval > 0:
            self.check_timer.start(self.config.check_interval * 1000)
    
    def _ensure_icons(self):
        """Ленивая инициализация иконок"""
        if self._icons_ready:
            return
        
        app = QApplication.instance()
        if app is None:
            return
        
        try:
            # 🔹 Пробуем загрузить кастомные иконки из branding
            if self.config.tray_icon_path:
                self.icon_normal = QIcon(str(self.config.tray_icon_path))
                logger.debug(f"Loaded custom tray icon: {self.config.tray_icon_path}")
            else:
                self.icon_normal = self._create_default_icon('#3498db', 'SD')
            
            if self.config.tray_attention_path:
                self.icon_attention = QIcon(str(self.config.tray_attention_path))
                logger.debug(f"Loaded custom attention icon: {self.config.tray_attention_path}")
            else:
                self.icon_attention = self._create_default_icon('#e74c3c', '!')
            
            self._icons_ready = True
            logger.debug("✅ Tray icons initialized")
        except Exception as e:
            logger.error(f"Icon creation error: {e}")
            self.icon_normal = self._create_default_icon('#3498db', 'SD')
            self.icon_attention = self._create_default_icon('#e74c3c', '!')
            self._icons_ready = True
    
    def _create_default_icon(self, color, text):
        """Создание иконки по умолчанию (64×64)"""
        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor(color))
        painter = QPainter(pixmap)
        painter.setPen(QColor('white'))
        font = QFont('Arial', 24, QFont.Bold)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), 0x0084, text)
        painter.end()
        return QIcon(pixmap)
    
    def _create_menu(self):
        """Контекстное меню"""
        self.tray_menu = QMenu()
        
        self.show_action = QAction('🪟 Показать', triggered=lambda: self.show_window_requested.emit())
        self.tray_menu.addAction(self.show_action)
        
        self.tray_menu.addSeparator()
        
        self.check_action = QAction('🔄 Проверить', triggered=self._manual_check)
        self.tray_menu.addAction(self.check_action)
        
        self.tray_menu.addSeparator()
        
        self.quit_action = QAction('❌ Выход', triggered=self._quit_app)
        self.tray_menu.addAction(self.quit_action)
    
    def _setup_tray(self):
        """Инициализация трея"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            logger.warning("⚠️ System tray not available")
            return
        
        self._ensure_icons()
        
        self.tray_icon = QSystemTrayIcon()
        self.tray_icon.setIcon(self.icon_normal if self._icons_ready else QIcon())
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.setToolTip('Клиент СервисДеск')
        self.tray_icon.activated.connect(self._on_tray_activated)
        
        app = QApplication.instance()
        if app:
            app.aboutToQuit.connect(self._on_app_quitting)
        
        self.tray_icon.show()
        logger.info("✅ System tray activated")
    
    def _on_tray_activated(self, reason):
        """Обработка кликов"""
        from PyQt5.QtWidgets import QSystemTrayIcon
        if reason == QSystemTrayIcon.Trigger:
            if self.has_updates:
                self._clear_attention()
            self.show_window_requested.emit()
        elif reason == QSystemTrayIcon.Context:
            logger.debug("Right click on tray icon")
    
    def _on_app_quitting(self):
        """Завершение приложения"""
        logger.debug("🔹 App quitting signal received")
        self.cleanup()
    
    def _on_check_timeout(self):
        """Периодическая проверка"""
        pass
    
    def _manual_check(self):
        """Ручная проверка"""
        send_system_notification('Проверка', 'Обновления заявок...')
    
    def notify_ticket_update(self, ticket_info):
        """Уведомление об обновлении"""
        if not self.config.notifications_enabled:
            return
        title = f"Заявка #{ticket_info.get('id', '?')}"
        message = f"{ticket_info.get('title', '')}\nСтатус: {ticket_info.get('status', '')}"
        send_system_notification(title, message)
        self._set_attention(True)
    
    def _set_attention(self, enabled):
        """Режим уведомления"""
        if not self._icons_ready:
            self._ensure_icons()
        if self.has_updates == enabled or not self.tray_icon:
            return
        self.has_updates = enabled
        icon = self.icon_attention if enabled else self.icon_normal
        if self._icons_ready and icon:
            self.tray_icon.setIcon(icon)
    
    def _clear_attention(self):
        """Сброс уведомления"""
        self._set_attention(False)
    
    def _quit_app(self):
        """Завершение"""
        logger.info("🔹 Quit requested from tray menu")
        self.cleanup()
        app = QApplication.instance()
        if app:
            app.quit()
    
    def cleanup(self):
        """Очистка"""
        logger.debug("🔹 Cleaning up tray manager")
        self.check_timer.stop()
        if self.tray_icon:
            self.tray_icon.hide()
            self.tray_icon.deleteLater()
            self.tray_icon = None