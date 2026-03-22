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
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QTextEdit, QComboBox, QPushButton, QMessageBox, QGroupBox
)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QFont
from glpi_api import GLPIAPIError

class TicketFormWidget(QWidget):
    ticket_created = pyqtSignal(int)  # Сигнал с ID созданной заявки
    
    def __init__(self, glpi_client, parent=None):
        super().__init__(parent)
        self.glpi_client = glpi_client
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Настройка формы"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)
        
        # Группа: Основная информация
        group = QGroupBox('📝 Информация о заявке')
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(12)
        
        # Заголовок
        title_layout = QHBoxLayout()
        title_layout.addWidget(QLabel('Тема:'))
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText('Краткое описание проблемы')
        title_layout.addWidget(self.title_input)
        group_layout.addLayout(title_layout)
        
        # Описание
        group_layout.addWidget(QLabel('Описание:'))
        self.content_input = QTextEdit()
        self.content_input.setPlaceholderText('Подробно опишите проблему, шаги воспроизведения, ожидаемый результат...')
        self.content_input.setMinimumHeight(120)
        group_layout.addWidget(self.content_input)
        
        # Приоритет
        priority_layout = QHBoxLayout()
        priority_layout.addWidget(QLabel('Приоритет:'))
        self.priority_combo = QComboBox()
        priorities = [
            (3, 'Средний'),
            (2, 'Низкий'),
            (4, 'Высокий'),
            (1, 'Очень низкий'),
            (5, 'Очень высокий')
        ]
        for code, name in priorities:
            self.priority_combo.addItem(name, code)
        priority_layout.addWidget(self.priority_combo)
        priority_layout.addStretch()
        group_layout.addLayout(priority_layout)
        
        layout.addWidget(group)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_cancel = QPushButton('Отмена')
        self.btn_cancel.clicked.connect(self._clear_form)
        btn_layout.addWidget(self.btn_cancel)
        
        self.btn_submit = QPushButton('✅ Создать заявку')
        self.btn_submit.setStyleSheet('background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #27ae60, stop:1 #219653);')
        self.btn_submit.clicked.connect(self._submit_ticket)
        btn_layout.addWidget(self.btn_submit)
        
        layout.addLayout(btn_layout)
        layout.addStretch()
    
    def focus_title(self):
        """Установка фокуса на поле заголовка"""
        self.title_input.setFocus()
    
    def _clear_form(self):
        """Очистка формы"""
        self.title_input.clear()
        self.content_input.clear()
        self.priority_combo.setCurrentIndex(0)
        self.title_input.setFocus()
    
    def _submit_ticket(self):
        """Отправка заявки"""
        title = self.title_input.text().strip()
        content = self.content_input.toPlainText().strip()
        urgency = self.priority_combo.currentData()
        
        if not title:
            QMessageBox.warning(self, 'Ошибка', 'Укажите тему заявки')
            self.title_input.setFocus()
            return
        
        if not content:
            QMessageBox.warning(self, 'Ошибка', 'Опишите проблему')
            self.content_input.setFocus()
            return
        
        # Блокировка кнопок
        self._set_enabled(False)
        
        try:
            ticket_id = self.glpi_client.create_ticket(title, content, urgency=urgency)
            self.ticket_created.emit(ticket_id)
            self._clear_form()
            QMessageBox.information(self, 'Успех', f'Заявка #{ticket_id} успешно создана!')
        except GLPIAPIError as e:
            QMessageBox.critical(self, 'Ошибка', str(e))
        finally:
            self._set_enabled(True)
    
    def _set_enabled(self, enabled):
        """Включение/отключение элементов"""
        self.title_input.setEnabled(enabled)
        self.content_input.setEnabled(enabled)
        self.priority_combo.setEnabled(enabled)
        self.btn_cancel.setEnabled(enabled)
        self.btn_submit.setEnabled(enabled)