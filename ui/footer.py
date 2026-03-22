# ui/footer.py — Футер с информацией о разработчике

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

from PyQt5.QtWidgets import QLabel, QHBoxLayout, QWidget
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

class FooterWidget(QWidget):
    """Виджет футера с информацией о разработке"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(45)  # Чуть уменьшим высоту
        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self):
        """Настройка интерфейса"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 5, 20, 5)
        layout.setSpacing(10)

        # 🔹 Левая часть: Информация о разработчике
        self.left_label = QLabel('Фокус.запрос — Идея и разработка kir7177')
        self.left_label.setFont(QFont('Arial', 9))
        self.left_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(self.left_label)

        layout.addStretch()

        # 🔹 Правая часть: Сделано в России
        self.right_label = QLabel('🇷🇺 Сделано в России')
        self.right_label.setFont(QFont('Arial', 9, QFont.Bold))
        self.right_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(self.right_label)

    def _apply_styles(self):
        """Применение стилей"""
        self.setStyleSheet('''
            QWidget {
                background-color: #ecf0f1;
            }
            QLabel {
                color: #7f8c8d;
                padding: 5px 10px;
            }
        ''')
