# ui/main_window.py — Главное окно (Версия 2.0 с футером)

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

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QStackedWidget, QTabWidget, QMessageBox, 
    QApplication, QShortcut
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QKeySequence
from .footer import FooterWidget
from .auth_dialog import AuthDialog
from .ticket_form import TicketFormWidget
from .ticket_list import TicketListWidget

class MainWindow(QMainWindow):
    logged_in = pyqtSignal(object, str)  # glpi_client, auth_method
    minimize_to_tray = pyqtSignal()
    
    def __init__(self, config, auth_manager, tray_manager=None):
        super().__init__()
        self.config = config
        self.auth_manager = auth_manager
        self.tray_manager = tray_manager
        self.glpi_client = None
        self.auth_method = None
        
        self.setWindowTitle('Клиент СервисДеск')
        self.setMinimumSize(self.config.window_width, self.config.window_height)
        
        self._setup_ui()
        self._setup_styles()
        self._setup_shortcuts()
        
        if self.tray_manager:
            self.tray_manager.show_window_requested.connect(self.show_and_activate)
        
        # Показываем диалог авторизации
        self._show_auth_dialog()
    
    def _setup_ui(self):
        """Настройка интерфейса"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        self.stacked = QStackedWidget()
        layout.addWidget(self.stacked)
        
        # Страница приложения (создаётся после входа)
        self.main_page = None
    
    def _show_auth_dialog(self):
        """Показ диалога авторизации"""
        dialog = AuthDialog(self.auth_manager, self.config, self)
        dialog.auth_completed.connect(self._on_auth_completed)
        dialog.exec_()
    
    def _on_auth_completed(self, method_id, username, password):
        """Обработка успешной авторизации"""
        from glpi_api import GLPIClient
        
        self.glpi_client = GLPIClient()
        self.auth_method = method_id
        
        # Инициализируем сессию
        success = self.glpi_client.init_session(username, password)
        
        if success:
            self._show_main_interface()
            self.logged_in.emit(self.glpi_client, method_id)
        else:
            QMessageBox.critical(self, 'Ошибка', 'Не удалось инициализировать сессию GLPI')
            self._show_auth_dialog()
    
    def _show_main_interface(self):
        """Отображение основного интерфейса"""
        if self.main_page is None:
            self.main_page = MainAppWidget(self.glpi_client, self.config, self.tray_manager)
            self.stacked.addWidget(self.main_page)
            self.main_page.minimize_requested.connect(self._minimize_to_tray)
        
        self.stacked.setCurrentWidget(self.main_page)
    
    def _minimize_to_tray(self):
        """Сворачивание в трей"""
        if self.config.minimize_to_tray:
            self.hide()
            self.minimize_to_tray.emit()
    
    def show_and_activate(self):
        """Показать и активировать окно"""
        self.showNormal()
        self.activateWindow()
        self.raise_()
        if self.tray_manager:
            self.tray_manager._clear_attention()
    
    def _setup_styles(self):
        """Стили интерфейса"""
        self.setStyleSheet('''
            QMainWindow {
                background-color: #f5f7fa;
            }
            QLabel {
                color: #2c3e50;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #3498db, stop:1 #2980b9);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #2980b9, stop:1 #2573a7);
            }
            QTabWidget::pane {
                border: 1px solid #dce4ec;
                border-radius: 4px;
                background: white;
            }
            QTabBar::tab {
                padding: 10px 20px;
                background: #ecf0f1;
                border: none;
                border-radius: 4px 4px 0 0;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background: white;
                border-bottom: 2px solid #3498db;
                font-weight: 500;
            }
        ''')
    
    def _setup_shortcuts(self):
        """Горячие клавиши"""
        quit_shortcut = QShortcut(QKeySequence('Ctrl+Q'), self)
        quit_shortcut.activated.connect(self._quit_application)
    
    def _quit_application(self):
        """Завершение приложения"""
        if hasattr(self, 'glpi_client') and self.glpi_client:
            self.glpi_client.kill_session()
        if self.tray_manager:
            self.tray_manager._quit_app()
        else:
            QApplication.quit()
    
    def closeEvent(self, event):
        """Обработка закрытия окна"""
        if self.config.minimize_to_tray:
            event.ignore()
            self._minimize_to_tray()
        else:
            if hasattr(self, 'glpi_client') and self.glpi_client:
                self.glpi_client.kill_session()
            event.accept()


class MainAppWidget(QWidget):
    minimize_requested = pyqtSignal()
    
    def __init__(self, glpi_client, config, tray_manager=None):
        super().__init__()
        self.glpi_client = glpi_client
        self.config = config
        self.tray_manager = tray_manager
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Настройка основного интерфейса"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Заголовок с кнопками
        header = QHBoxLayout()
        title = QLabel('📋 Мои заявки')
        title.setFont(QFont('Arial', 18, QFont.Bold))
        header.addWidget(title)

        header.addStretch()

        # Кнопки управления
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.btn_create = QPushButton('➕ Новая заявка')
        self.btn_create.clicked.connect(self._show_create_form)
        btn_layout.addWidget(self.btn_create)

        self.btn_refresh = QPushButton('🔄 Обновить')
        self.btn_refresh.clicked.connect(self._refresh_tickets)
        btn_layout.addWidget(self.btn_refresh)

        self.btn_minimize = QPushButton('🗕 Свернуть')
        self.btn_minimize.clicked.connect(lambda: self.minimize_requested.emit())
        btn_layout.addWidget(self.btn_minimize)

        header.addLayout(btn_layout)
        layout.addLayout(header)

        # 🔹 УБРАНА разделительная линия - просто переходим к вкладкам

        # Вкладки
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self.ticket_list = TicketListWidget(self.glpi_client)
        self.tabs.addTab(self.ticket_list, '📋 Список')

        self.ticket_form = TicketFormWidget(self.glpi_client)
        self.ticket_form.ticket_created.connect(self._on_ticket_created)
        self.tabs.addTab(self.ticket_form, '✏️ Создать')

        self.tabs.setCurrentIndex(0)
        layout.addWidget(self.tabs)

        # Статус бар
        self.status_label = QLabel('Готов к работе')
        self.status_label.setStyleSheet('color: #7f8c8d; font-size: 12px;')
        layout.addWidget(self.status_label)

        # ===== ФУТЕР =====
        from .footer import FooterWidget
        footer = FooterWidget()
        layout.addWidget(footer)
    
    def _show_create_form(self):
        """Показать форму создания заявки"""
        self.tabs.setCurrentWidget(self.ticket_form)
        self.ticket_form.focus_title()
    
    def _on_ticket_created(self, ticket_id):
        """Обработка успешного создания заявки"""
        self.status_label.setText(f'✅ Заявка #{ticket_id} создана')
        self.tabs.setCurrentIndex(0)
        self._refresh_tickets()
    
    def _refresh_tickets(self):
        """Обновление списка заявок"""
        self.status_label.setText('🔄 Обновление...')
        self.ticket_list.load_tickets()
        self.status_label.setText('✓ Обновлено')
