# glpi_api.py — Клиент GLPI API (версия 6.1: исправленные статусы)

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

import requests
import logging
from config import Config

logger = logging.getLogger(__name__)

class GLPIAPIError(Exception):
    """Исключение для ошибок GLPI API"""
    pass

class GLPIClient:
    # 🔹 Карта номеров полей GLPI для поиска заявок
    TICKET_FIELDS = {
        'id': '2',
        'name': '1',
        'status': '12',
        'urgency': '3',
        'date_creation': '19',
        'time_to_resolve': '18',
        'content': '7',
        'requester_id': '4',
        'category': '10',
    }
    
    # 🔹 Карта полей для сортировки
    SORT_FIELDS = {
        0: '2',    # ID
        1: '1',    # Тема
        2: '12',   # Статус
        3: '3',    # Приоритет
        4: '19',   # Дата создания
        5: '18',   # Срок
    }
    
    def __init__(self):
        self.config = Config()
        self.session_token = None
        self.session = requests.Session()
        self.session.verify = self.config.verify_ssl
        self.current_user_id = None
        self.current_user_login = None
        
        if not self.config.verify_ssl:
            try:
                from urllib3.exceptions import InsecureRequestWarning
                requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
            except:
                pass
    
    def init_session(self, username, password):
        """Инициализация сессии + получение user_id"""
        url = f"{self.config.glpi_api_url}/initSession"
        headers = {
            'App-Token': self.config.app_token,
            'Content-Type': 'application/json'
        }
        
        auth_login = username.split('@')[0] if '@' in username else username
        data = {'login': auth_login, 'password': password}
        
        try:
            logger.debug(f"GLPI API: POST {url}")
            response = self.session.post(url, headers=headers, json=data, timeout=30)
            
            if response.status_code >= 400:
                logger.debug(f"Response: {response.text[:300]}")
            
            if response.status_code in (400, 401):
                logger.error(f"❌ GLPI {response.status_code}: {response.text}")
                return False
            
            response.raise_for_status()
            result = response.json()
            
            if 'session_token' in result:
                self.session_token = result['session_token']
                self.session.headers.update({
                    'Session-Token': self.session_token,
                    'App-Token': self.config.app_token
                })
                logger.info(f"✅ Сессия инициализирована: {auth_login}")
                self.current_user_login = auth_login
                self.current_user_id = self._get_user_id_from_session()
                if self.current_user_id:
                    logger.info(f"✅ User ID из сессии: {self.current_user_id}")
                return True
            else:
                logger.error(f"❌ Нет session_token: {result}")
                return False
                
        except requests.exceptions.JSONDecodeError as e:
            logger.error(f"❌ JSON error: {e}")
            raise GLPIAPIError("Неверный ответ от GLPI")
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Request error: {e}")
            raise GLPIAPIError(f"Ошибка подключения к GLPI: {e}")
    
    def _get_user_id_from_session(self):
        """Получение user_id из getFullSession"""
        if not self.session_token:
            return None
        
        url = f"{self.config.glpi_api_url}/getFullSession"
        headers = {
            'Session-Token': self.session_token,
            'App-Token': self.config.app_token
        }
        
        try:
            response = self.session.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                session = data.get('session', {})
                
                for key in ['glpiID', 'valid_id']:
                    if key in session and isinstance(session[key], int) and session[key] > 0:
                        return session[key]
                
                for container in ['glpi_active_user', 'active_user', 'user']:
                    if container in session and isinstance(session[container], dict):
                        uid = session[container].get('id')
                        if isinstance(uid, int) and uid > 0:
                            return uid
            else:
                logger.warning(f"getFullSession failed: {response.status_code}")
        except Exception as e:
            logger.debug(f"Error getting user_id: {e}")
        
        return None
    
    def kill_session(self):
        """Завершение сессии"""
        if not self.session_token:
            return
        try:
            self.session.get(
                f"{self.config.glpi_api_url}/killSession",
                headers={'Session-Token': self.session_token, 'App-Token': self.config.app_token},
                timeout=10
            )
        except:
            pass
        finally:
            self.session_token = None
            self.current_user_id = None
            self.current_user_login = None
    
    def create_ticket(self, title, content, category_id=None, urgency=3):
        """Создание заявки"""
        if not self.session_token:
            raise GLPIAPIError("Сессия не инициализирована")
        
        url = f"{self.config.glpi_api_url}/Ticket"
        headers = {
            'Content-Type': 'application/json',
            'Session-Token': self.session_token,
            'App-Token': self.config.app_token
        }
        
        user_id = self._get_current_user_id()
        ticket_data = {'input': {'name': title, 'content': content, 'urgency': urgency}}
        
        if user_id and user_id > 0:
            ticket_data['input']['_users_id_requester'] = user_id
        
        if category_id:
            ticket_data['input']['itilcategories_id'] = category_id
        
        try:
            response = self.session.post(url, headers=headers, json=ticket_data, timeout=30)
            if response.status_code >= 400:
                logger.error(f"Create error {response.status_code}: {response.text[:300]}")
            response.raise_for_status()
            result = response.json()
            
            if 'id' in result:
                logger.info(f"✅ Заявка создана: #{result['id']}")
                return result['id']
            raise GLPIAPIError(f"Ошибка: {result}")
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Ошибка создания: {e}")
            raise GLPIAPIError(f"Не удалось создать заявку: {e}")
    
    def _parse_ticket_row(self, row):
        """Парсинг одной строки ответа search/Ticket"""
        if not isinstance(row, dict):
            return None
        
        if 'raw' in row and isinstance(row['raw'], dict):
            data = row['raw']
        else:
            data = row
        
        ticket = {}
        
        ticket['id'] = data.get(self.TICKET_FIELDS['id']) or data.get('id')
        if not ticket['id']:
            return None
        
        ticket['title'] = data.get(self.TICKET_FIELDS['name']) or data.get('name') or 'Без названия'
        
        status_code = data.get(self.TICKET_FIELDS['status']) or data.get('status')
        ticket['status_code'] = status_code
        ticket['status'] = self._parse_status(status_code)
        
        priority_code = data.get(self.TICKET_FIELDS['urgency']) or data.get('urgency')
        ticket['priority_code'] = priority_code
        ticket['priority'] = self._parse_priority(priority_code)
        
        ticket['created'] = data.get(self.TICKET_FIELDS['date_creation']) or data.get('date_creation') or ''
        ticket['due_date'] = data.get(self.TICKET_FIELDS['time_to_resolve']) or data.get('time_to_resolve') or ''
        
        content = data.get(self.TICKET_FIELDS['content']) or data.get('content') or ''
        if content and len(content) > 200:
            ticket['content'] = content[:200] + '...'
        else:
            ticket['content'] = content
        
        return ticket
    
    def get_user_tickets(self, user_id=None, limit=50, sort_field=19, sort_order='DESC'):
        """Получение списка заявок пользователя"""
        if not self.session_token:
            raise GLPIAPIError("Сессия не инициализирована")
        
        if user_id is None:
            user_id = self._get_current_user_id()
        
        url = f"{self.config.glpi_api_url}/search/Ticket"
        headers = {
            'Session-Token': self.session_token,
            'App-Token': self.config.app_token
        }
        
        params_list = [
            f'is_deleted=0',
            f'sort={sort_field}',
            f'order={sort_order}',
            f'range=0-{limit-1}'
        ]
        
        if user_id and user_id > 0:
            params_list.extend([
                'criteria[0][field]=4',
                'criteria[0][searchtype]=equals',
                f'criteria[0][value]={user_id}'
            ])
        
        try:
            params_dict = {}
            for item in params_list:
                if '=' in item:
                    key, val = item.split('=', 1)
                    params_dict[key] = val
            
            response = self.session.get(url, headers=headers, params=params_dict, timeout=30)
            
            if response.status_code >= 400:
                logger.error(f"GLPI search error {response.status_code}: {response.text[:500]}")
            
            response.raise_for_status()
            result = response.json()
            
            tickets = []
            rows = []
            total = result.get('totalcount', 0)
            
            if 'data' in result and isinstance(result['data'], list):
                rows = result['data']
            elif 'data' in result and isinstance(result['data'], dict) and 'rows' in result['data']:
                rows = result['data']['rows']
            elif 'rows' in result and isinstance(result['rows'], list):
                rows = result['rows']
            else:
                logger.warning(f"Неизвестный формат ответа")
                return []
            
            for row in rows:
                ticket = self._parse_ticket_row(row)
                if ticket:
                    tickets.append(ticket)
            
            logger.info(f"✅ Получено заявок: {len(tickets)} (из {total} доступных)")
            return tickets
            
        except requests.exceptions.JSONDecodeError as e:
            logger.error(f"❌ JSON decode error: {e}")
            raise GLPIAPIError("Неверный формат ответа от GLPI")
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Request error: {e}")
            raise GLPIAPIError(f"Не удалось получить заявки: {e}")
    
    def _get_current_user_id(self):
        """Возвращает кэшированный user_id"""
        if self.current_user_id is not None and self.current_user_id > 0:
            return self.current_user_id
        if self.session_token:
            uid = self._get_user_id_from_session()
            if uid:
                self.current_user_id = uid
                return uid
        return None
    
    def _parse_status(self, status_code):
        """
        Преобразование кода статуса в текст
        🔹 Исправлено под вашу конфигурацию GLPI
        """
        statuses = {
            1: 'Новая',
            2: 'В работе',
            3: 'Ожидает работ',
            4: 'Ожидает',
            5: 'Решена',
            6: 'Закрыта'
        }
        try:
            return statuses.get(int(status_code), f'Статус {status_code}')
        except (ValueError, TypeError):
            return 'Неизвестно'
    
    def _parse_priority(self, priority_code):
        """Преобразование кода приоритета в текст"""
        priorities = {
            1: 'Очень низкий',
            2: 'Низкий',
            3: 'Средний',
            4: 'Высокий',
            5: 'Очень высокий'
        }
        try:
            return priorities.get(int(priority_code), f'Приоритет {priority_code}')
        except (ValueError, TypeError):
            return 'Средний'