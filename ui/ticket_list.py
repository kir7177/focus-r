# ui/ticket_list.py — Список заявок с пагинацией, сортировкой и фильтром (исправленная версия)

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
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, 
    QHeaderView, QCheckBox, QComboBox, QLabel, QPushButton, QFrame,
    QApplication
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QBrush
from glpi_api import GLPIAPIError
import datetime

class TicketListWidget(QWidget):
    """Виджет списка заявок с расширенными функциями"""
    tickets_loaded = pyqtSignal(list)
    
    # Карта цветов для статусов
    STATUS_COLORS = {
        'Новая': '#3498db',           # синий
        'В работе': '#2980b9',        # тёмно-синий (было: 'В обработке')
        'Ожидает работ': '#9b59b6',   # фиолетовый (новый статус)
        'Ожидает': '#f39c12',         # оранжевый (было: 'В обработке')
        'Решена': '#27ae60',          # зелёный (было: 'Закрыта')
        'Закрыта': '#7f8c8d'          # серый (было: 'Отклонена')
    }
    
    # Карта цветов для приоритетов
    PRIORITY_COLORS = {
        'Очень высокий': '#e74c3c',
        'Высокий': '#e67e22',
        'Средний': '#f1c40f',
        'Низкий': '#3498db',
        'Очень низкий': '#95a5a6'
    }
    
    def __init__(self, glpi_client, parent=None):
        super().__init__(parent)
        self.glpi_client = glpi_client
        self.all_tickets = []  # Все загруженные заявки
        self.displayed_tickets = []  # Отфильтрованные для отображения
        
        # Параметры пагинации и сортировки
        self.current_page = 1
        self.per_page = 20
        self.sort_column = 4  # По умолчанию сортировка по дате создания
        self.sort_order = 'DESC'
        self.show_closed = False  # По умолчанию скрыть закрытые
        
        self._setup_ui()
        self.load_tickets()
    
    def _setup_ui(self):
        """Настройка интерфейса"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        
        # 🔹 Панель управления (фильтры, пагинация)
        control_panel = self._create_control_panel()
        layout.addWidget(control_panel)
        
        # 🔹 Таблица заявок
        self.table = QTableWidget()
        self._setup_table()
        layout.addWidget(self.table)
        
        # 🔹 Статус бар
        self.status_label = QLabel('')
        self.status_label.setStyleSheet('color: #7f8c8d; font-size: 11px;')
        layout.addWidget(self.status_label)
    
    def _create_control_panel(self):
        """Создание панели управления"""
        panel = QFrame()
        panel.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        panel_layout = QHBoxLayout(panel)
        panel_layout.setContentsMargins(10, 8, 10, 8)
        
        # 🔹 Чекбокс "Отображать закрытые"
        self.chk_show_closed = QCheckBox('Отображать закрытые')
        self.chk_show_closed.setChecked(False)
        self.chk_show_closed.stateChanged.connect(self._on_filter_changed)
        panel_layout.addWidget(self.chk_show_closed)
        
        panel_layout.addStretch()
        
        # 🔹 Выбор количества на странице
        lbl_per_page = QLabel('На странице:')
        lbl_per_page.setStyleSheet('font-size: 12px;')
        panel_layout.addWidget(lbl_per_page)
        
        self.combo_per_page = QComboBox()
        self.combo_per_page.addItems(['10', '20', '50', '100'])
        self.combo_per_page.setCurrentText('20')
        self.combo_per_page.currentTextChanged.connect(self._on_per_page_changed)
        self.combo_per_page.setFixedWidth(60)
        panel_layout.addWidget(self.combo_per_page)
        
        panel_layout.addStretch()
        
        # 🔹 Кнопки пагинации
        self.btn_prev = QPushButton('◀ Пред.')
        self.btn_prev.clicked.connect(self._prev_page)
        self.btn_prev.setFixedWidth(100)
        panel_layout.addWidget(self.btn_prev)
        
        self.lbl_page = QLabel('Стр. 1')
        self.lbl_page.setAlignment(Qt.AlignCenter)
        self.lbl_page.setFixedWidth(100)
        panel_layout.addWidget(self.lbl_page)
        
        self.btn_next = QPushButton('След. ▶')
        self.btn_next.clicked.connect(self._next_page)
        self.btn_next.setFixedWidth(100)
        panel_layout.addWidget(self.btn_next)
        
        # 🔹 Кнопка обновления
        self.btn_refresh = QPushButton('🔄 Обновить')
        self.btn_refresh.clicked.connect(self.load_tickets)
        panel_layout.addWidget(self.btn_refresh)
        
        return panel
    
    def _setup_table(self):
        """Настройка таблицы"""
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            'ID', 'Тема', 'Статус', 'Приоритет', 'Создана', 'Срок'
        ])
        
        # Настройка заголовков
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)      # ID
        header.setSectionResizeMode(1, QHeaderView.Stretch)    # Тема
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # Статус
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Приоритет
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Создана
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Срок
        header.setFont(QFont('Arial', 9, QFont.Bold))
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        
        # 🔹 Сделать заголовки кликабельными для сортировки
        header.setSectionsClickable(True)
        header.sectionClicked.connect(self._on_header_clicked)
        
        # Настройка строк
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSortingEnabled(False)  # Отключаем встроенную сортировку
        
        # Двойной клик — копировать ID
        self.table.doubleClicked.connect(self._on_row_double_click)
    
    def _on_header_clicked(self, logical_index):
        """Обработка клика по заголовку колонки"""
        # Меняем порядок сортировки если кликнули по той же колонке
        if logical_index == self.sort_column:
            self.sort_order = 'DESC' if self.sort_order == 'ASC' else 'ASC'
        else:
            self.sort_column = logical_index
            self.sort_order = 'ASC' if logical_index == 0 else 'DESC'  # ID по убыванию
        
        # 🔹 Применяем сортировку и обновляем таблицу
        self._apply_filters_and_sort()
        self._populate_table()
        self._update_sort_indicator()
    
    def _update_sort_indicator(self):
        """Обновление визуального индикатора сортировки"""
        header = self.table.horizontalHeader()
        
        # 🔹 Исправлено: setSortIndicator принимает (column, order)
        order = Qt.AscendingOrder if self.sort_order == 'ASC' else Qt.DescendingOrder
        header.setSortIndicator(self.sort_column, order)
        # 🔹 Показываем индикатор (без аргумента column)
        header.setSortIndicatorShown(True)
    
    def _on_filter_changed(self, state):
        """Обработка изменения фильтра"""
        # 🔹 Исправлено: проверяем состояние чекбокса
        self.show_closed = (state == Qt.Checked)
        self.current_page = 1  # Сброс на первую страницу при изменении фильтра
        self._apply_filters_and_sort()
        self._populate_table()
        self._update_pagination_controls()
    
    def _on_per_page_changed(self, value):
        """Обработка изменения количества на странице"""
        self.per_page = int(value)
        self.current_page = 1
        self._populate_table()
        self._update_pagination_controls()
    
    def _prev_page(self):
        """Переход на предыдущую страницу"""
        if self.current_page > 1:
            self.current_page -= 1
            self._populate_table()
            self._update_pagination_controls()
    
    def _next_page(self):
        """Переход на следующую страницу"""
        total_pages = (len(self.displayed_tickets) + self.per_page - 1) // self.per_page
        if self.current_page < total_pages:
            self.current_page += 1
            self._populate_table()
            self._update_pagination_controls()
    
    def load_tickets(self):
        """Загрузка списка заявок"""
        self.status_label.setText('🔄 Загрузка...')
        self.table.setEnabled(False)
        
        try:
            # Загружаем больше заявок для клиентской пагинации
            limit = self.per_page * 5  # Загружаем в 5 раз больше для буфера
            tickets = self.glpi_client.get_user_tickets(limit=limit)
            
            self.all_tickets = tickets
            self._apply_filters_and_sort()
            self._populate_table()
            self._update_pagination_controls()
            
            self.tickets_loaded.emit(tickets)
            self.status_label.setText(f'✓ Загружено: {len(tickets)}')
            
        except GLPIAPIError as e:
            self._show_error(str(e))
        finally:
            self.table.setEnabled(True)
    
    def _apply_filters_and_sort(self):
        """Применение фильтров и сортировки к данным"""
        # 🔹 Исправлено: правильный фильтр закрытых заявок
        if not self.show_closed:
            # Скрываем заявки со статусом "Закрыта"
            filtered = [t for t in self.all_tickets if t.get('status') != 'Закрыта']
            print(f"DEBUG: Фильтр закрытых: {len(self.all_tickets)} -> {len(filtered)} (скрыто {len(self.all_tickets) - len(filtered)})")
        else:
            filtered = self.all_tickets[:]
            print(f"DEBUG: Показываем все: {len(filtered)} заявок")
        
        # 🔹 Сортировка по колонке
        sort_key_map = {
            0: lambda t: int(t.get('id') or 0),           # ID
            1: lambda t: t.get('title', '').lower(),      # Тема
            2: lambda t: t.get('status', ''),             # Статус
            3: lambda t: int(t.get('priority_code') or 0), # Приоритет (код)
            4: lambda t: t.get('created', ''),            # Дата создания
            5: lambda t: t.get('due_date', '')            # Срок
        }
        
        sort_key = sort_key_map.get(self.sort_column, lambda t: 0)
        reverse = (self.sort_order == 'DESC')
        
        # Особая обработка для дат
        if self.sort_column in (4, 5):
            def date_key(t):
                val = sort_key(t)
                try:
                    return datetime.datetime.fromisoformat(val.replace('Z', '+00:00'))
                except:
                    return datetime.datetime.min
            filtered.sort(key=date_key, reverse=reverse)
        else:
            filtered.sort(key=sort_key, reverse=reverse)
        
        self.displayed_tickets = filtered
        print(f"DEBUG: После сортировки: {len(self.displayed_tickets)} заявок")
    
    def _populate_table(self):
        """Заполнение таблицы с учётом пагинации"""
        self.table.setRowCount(0)
        
        if not self.displayed_tickets:
            self.status_label.setText('Нет заявок для отображения')
            return
        
        # 🔹 Пагинация: вычисляем диапазон
        start_idx = (self.current_page - 1) * self.per_page
        end_idx = min(start_idx + self.per_page, len(self.displayed_tickets))
        page_tickets = self.displayed_tickets[start_idx:end_idx]
        
        print(f"DEBUG: Пагинация: страница {self.current_page}, показываем {len(page_tickets)} из {len(self.displayed_tickets)}")
        
        for i, ticket in enumerate(page_tickets):
            self.table.insertRow(i)
            
            # ID
            id_val = ticket.get('id', '')
            id_item = QTableWidgetItem(str(id_val))
            id_item.setTextAlignment(Qt.AlignCenter)
            id_item.setFont(QFont('Arial', 9, QFont.Bold))
            self.table.setItem(i, 0, id_item)
            
            # Тема
            title_val = ticket.get('title', 'Без названия')
            title_item = QTableWidgetItem(str(title_val))
            self.table.setItem(i, 1, title_item)
            
            # Статус с цветом
            status = ticket.get('status', '')
            status_item = QTableWidgetItem(status)
            self._style_status(status_item, status)
            self.table.setItem(i, 2, status_item)
            
            # Приоритет с цветом
            priority = ticket.get('priority', '')
            priority_item = QTableWidgetItem(priority)
            self._style_priority(priority_item, priority)
            self.table.setItem(i, 3, priority_item)
            
            # Дата создания
            created = self._format_date(ticket.get('created', ''))
            created_item = QTableWidgetItem(created)
            created_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(i, 4, created_item)
            
            # Срок решения
            due_date = ticket.get('due_date', '')
            due = self._format_date(due_date) if due_date else '—'
            due_item = QTableWidgetItem(due)
            due_item.setTextAlignment(Qt.AlignCenter)
            if due_date and self._is_overdue(due_date):
                due_item.setForeground(QBrush(QColor('#e74c3c')))
                due_item.setFont(QFont('Arial', 9, QFont.Bold))
            self.table.setItem(i, 5, due_item)
    
    def _update_pagination_controls(self):
        """Обновление элементов управления пагинацией"""
        total = len(self.displayed_tickets)
        total_pages = (total + self.per_page - 1) // self.per_page if total > 0 else 1
        
        self.lbl_page.setText(f'Стр. {self.current_page}/{total_pages}')
        self.btn_prev.setEnabled(self.current_page > 1)
        self.btn_next.setEnabled(self.current_page < total_pages)
        
        # Обновляем статус
        if total > 0:
            start = (self.current_page - 1) * self.per_page + 1
            end = min(self.current_page * self.per_page, total)
            status_text = f'Показано {start}-{end} из {total}'
        else:
            status_text = 'Нет заявок'
        
        # Считаем закрытые
        closed_count = sum(1 for t in self.all_tickets if t.get('status') == 'Закрыта')
        if not self.show_closed and closed_count > 0:
            status_text += f' (скрыто закрытых: {closed_count})'
        
        self.status_label.setText(status_text)
    
    def _style_status(self, item, status):
        """Цветовое оформление статуса"""
        color = self.STATUS_COLORS.get(status, '#7f8c8d')
        item.setBackground(QBrush(QColor(color)))
        item.setForeground(QBrush(QColor('white')))
        item.setTextAlignment(Qt.AlignCenter)
        item.setFont(QFont('Arial', 9, QFont.Bold))
    
    def _style_priority(self, item, priority):
        """Цветовое оформление приоритета"""
        color = self.PRIORITY_COLORS.get(priority, '#7f8c8d')
        item.setBackground(QBrush(QColor(color)))
        # Белый текст для тёмных цветов, тёмный для светлых
        if priority in ['Очень высокий', 'Высокий', 'Средний']:
            item.setForeground(QBrush(QColor('white')))
        else:
            item.setForeground(QBrush(QColor('#2c3e50')))
        item.setTextAlignment(Qt.AlignCenter)
        item.setFont(QFont('Arial', 9, QFont.Bold))
    
    def _format_date(self, date_str):
        """Форматирование даты"""
        if not date_str:
            return '—'
        try:
            dt = datetime.datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return dt.strftime('%d.%m.%Y %H:%M')
        except:
            return date_str[:19] if len(date_str) >= 19 else date_str
    
    def _is_overdue(self, due_date):
        """Проверка просрочки"""
        try:
            due = datetime.datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            return due < datetime.datetime.now(due.tzinfo)
        except:
            return False
    
    def _on_row_double_click(self, index):
        """Обработка двойного клика по строке"""
        row = index.row()
        item = self.table.item(row, 0)
        if item:
            ticket_id = item.text()
            # Копируем ID в буфер обмена
            QApplication.clipboard().setText(f"#{ticket_id}")
    
    def _show_error(self, message):
        """Отображение ошибки в таблице"""
        self.table.setRowCount(1)
        self.table.setColumnCount(1)
        self.table.setHorizontalHeaderLabels(['Ошибка'])
        error_item = QTableWidgetItem(f'❌ {message}')
        error_item.setForeground(QBrush(QColor('#e74c3c')))
        self.table.setItem(0, 0, error_item)
        self.status_label.setText('Ошибка загрузки')
