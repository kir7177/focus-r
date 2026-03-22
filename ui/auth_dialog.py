# ui/auth_dialog.py — Диалог авторизации с выбором метода (Версия 2.0)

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
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QComboBox, QMessageBox, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap
from pathlib import Path
from .footer import FooterWidget

class AuthDialog(QDialog):
    """Диалог авторизации с поддержкой нескольких методов"""
    
    auth_completed = pyqtSignal(str, str, str)  # method_id, username, password
    
    def __init__(self, auth_manager, config, parent=None):
        super().__init__(parent)
        self.auth_manager = auth_manager
        self.config = config
        
        self.setWindowTitle('ФОКУС.запрос - Клиент СервисДеск')
        self.setMinimumSize(500, 550)
        self.setModal(True)
        
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Настройка интерфейса"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)
        
        # 🔹 Логотип или заголовок
        if self.config.logo_path:
            logo_label = QLabel()
            pixmap = QPixmap(str(self.config.logo_path))
            pixmap = pixmap.scaled(200, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_label.setPixmap(pixmap)
            logo_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(logo_label)
        else:
            title = QLabel('🎫 ФОКУС.запрос')
            title.setFont(QFont('Arial', 24, QFont.Bold))
            title.setAlignment(Qt.AlignCenter)
            layout.addWidget(title)
            
            subtitle = QLabel('Клиент системы управления заявками в ИТ-службу')
            subtitle.setFont(QFont('Arial', 10))
            subtitle.setAlignment(Qt.AlignCenter)
            subtitle.setStyleSheet('color: gray;')
            layout.addWidget(subtitle)
        
        layout.addSpacing(20)
        
        # 🔹 Форма входа с labels слева
        form_frame = QFrame()
        form_layout = QVBoxLayout(form_frame)
        form_layout.setSpacing(25)
        
        # ===== ЛОГИН =====
        login_layout = QHBoxLayout()
        login_layout.setSpacing(10)
        
        login_label = QLabel('Логин:')
        login_label.setFont(QFont('Arial', 10, QFont.Bold))
        login_label.setFixedWidth(140)
        login_layout.addWidget(login_label)
        
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText('Введите логин')
        self.login_input.setFont(QFont('Arial', 10))
        self.login_input.setFixedHeight(35)
        
        # Авто-подстановка имени пользователя для LDAP
        if self.auth_manager.get_default_provider() and \
           self.auth_manager.get_default_provider().method_id == 'ldap' and \
           self.config.ldap_auto_login:
            import os
            try:
                self.login_input.setText(os.getlogin())
            except:
                pass
        
        login_layout.addWidget(self.login_input)
        form_layout.addLayout(login_layout)
        
        # ===== ПАРОЛЬ =====
        password_layout = QHBoxLayout()
        password_layout.setSpacing(10)
        
        password_label = QLabel('Пароль:')
        password_label.setFont(QFont('Arial', 10, QFont.Bold))
        password_label.setFixedWidth(140)
        password_layout.addWidget(password_label)
        
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText('Введите пароль')
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setFont(QFont('Arial', 10))
        self.password_input.setFixedHeight(35)
        self.password_input.returnPressed.connect(self._on_login_clicked)
        password_layout.addWidget(self.password_input)
        form_layout.addLayout(password_layout)
        
        # ===== МЕТОД АУТЕНТИФИКАЦИИ =====
        if self.config.allow_auth_switch and len(self.auth_manager.providers) > 1:
            method_layout = QHBoxLayout()
            method_layout.setSpacing(10)
            
            method_label = QLabel('Авторизация:')
            method_label.setFont(QFont('Arial', 10, QFont.Bold))
            method_label.setFixedWidth(140)
            method_layout.addWidget(method_label)
            
            self.method_combo = QComboBox()
            self.method_combo.setFixedHeight(35)
            self.method_combo.setFont(QFont('Arial', 10))
            
            methods = self.auth_manager.get_available_methods()
            for i, method in enumerate(methods):
                self.method_combo.addItem(f"{method['name']} — {method['description']}", method['id'])
                if method['default'] or method['id'] == self.auth_manager.last_choice:
                    self.method_combo.setCurrentIndex(i)
            
            method_layout.addWidget(self.method_combo)
            form_layout.addLayout(method_layout)
            
            # Кнопка смены метода
            self.btn_switch = QPushButton('🔄 Сменить тип авторизации')
            self.btn_switch.setFlat(True)
            self.btn_switch.setStyleSheet('color: #3498db; text-decoration: underline;')
            self.btn_switch.clicked.connect(self._on_switch_method)
            form_layout.addWidget(self.btn_switch)
        
        layout.addWidget(form_frame)
        
        layout.addSpacing(5)
        
        # ===== КНОПКА ВХОДА =====
        self.btn_login = QPushButton('🚀 Войти')
        self.btn_login.setFixedHeight(45)
        self.btn_login.setFont(QFont('Arial', 12, QFont.Bold))
        self.btn_login.clicked.connect(self._on_login_clicked)
        layout.addWidget(self.btn_login)
        
        # Статус
        self.status_label = QLabel('')
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        
        # ===== ФУТЕР =====
        footer = FooterWidget()
        layout.addWidget(footer)
        
        layout.addStretch()
    
    def _apply_styles(self):
        """Применение стилей"""
        self.setStyleSheet('''
            QDialog {
                background-color: #f5f7fa;
            }
            QLabel {
                color: #2c3e50;
            }
            QLineEdit {
                padding: 8px;
                border: 2px solid #bdc3c7;
                border-radius: 6px;
                background: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #3498db, stop:1 #2980b9);
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: 200;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #2980b9, stop:1 #2573a7);
            }
            QPushButton:disabled {
                background: #bdc3c7;
                color: #7f8c8d;
            }
            QComboBox {
                padding: 8px;
                border: 2px solid #bdc3c7;
                border-radius: 6px;
                background: white;
            }
            QFrame {
                background: white;
                border-radius: 8px;
                padding: 20px;
            }
        ''')
    
    def _on_login_clicked(self):
        """Обработка кнопки входа"""
        username = self.login_input.text().strip()
        password = self.password_input.text()
        
        if not username or not password:
            self.status_label.setText('⚠️ Введите логин и пароль')
            self.status_label.setStyleSheet('color: #e67e22;')
            return
        
        # Получаем выбранный метод
        method_id = 'ldap'  # по умолчанию
        if hasattr(self, 'method_combo'):
            method_id = self.method_combo.currentData()
        
        # Блокируем интерфейс
        self._set_enabled(False)
        self.status_label.setText('🔄 Выполняется вход...')
        self.status_label.setStyleSheet('color: #3498db;')
        
        # Выполняем аутентификацию
        result = self.auth_manager.authenticate(method_id, username, password)
        
        if result.success:
            self.status_label.setText('✅ Успешный вход!')
            self.status_label.setStyleSheet('color: #27ae60;')
            self.auth_completed.emit(method_id, username, password)
            self.accept()
        else:
            self.status_label.setText(f'❌ {result.message}')
            self.status_label.setStyleSheet('color: #e74c3c;')
            self._set_enabled(True)
            self.password_input.clear()
            self.password_input.setFocus()
    
    def _on_switch_method(self):
        """Обработка кнопки смены метода"""
        QMessageBox.information(
            self,
            'Методы авторизации',
            'Доступные методы:\n\n' +
            '\n'.join([f"• {m['name']}: {m['description']}" 
                      for m in self.auth_manager.get_available_methods()])
        )
    
    def _set_enabled(self, enabled):
        """Включение/отключение элементов"""
        self.login_input.setEnabled(enabled)
        self.password_input.setEnabled(enabled)
        self.btn_login.setEnabled(enabled)
        if hasattr(self, 'method_combo'):
            self.method_combo.setEnabled(enabled)
        if hasattr(self, 'btn_switch'):
            self.btn_switch.setEnabled(enabled)
