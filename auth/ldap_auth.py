# auth/ldap_auth.py — LDAP/FreeIPA аутентификация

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
from .base import AuthProvider, AuthResult

logger = logging.getLogger(__name__)

class LDAPAuthProvider(AuthProvider):
    """Провайдер аутентификации через LDAP/FreeIPA"""
    
    @property
    def name(self) -> str:
        domain = self.config.ldap_domain or 'LDAP'
        return f'LDAP ({domain})'
    
    @property
    def method_id(self) -> str:
        return 'ldap'
    
    def is_available(self) -> bool:
        return bool(self.config.ldap_servers)
    
    def get_description(self) -> str:
        servers = self.config.ldap_servers
        if servers:
            return f'Доменная учётная запись ({servers[0]})'
        return 'Доменная учётная запись'
    
    def authenticate(self, username: str, password: str) -> AuthResult:
        """Аутентификация через GLPI API с LDAP-учётными данными"""
        if not username or not password:
            return AuthResult(False, 'Введите логин и пароль')
        
        # Формируем логин (без домена для GLPI API)
        auth_login = username.split('@')[0] if '@' in username else username
        
        try:
            # Инициализация сессии GLPI
            url = f"{self.config.glpi_api_url}/initSession"
            headers = {
                'App-Token': self.config.app_token,
                'Content-Type': 'application/json'
            }
            
            data = {
                'login': auth_login,
                'password': password
            }
            
            response = requests.post(url, headers=headers, json=data, timeout=30, verify=self.config.verify_ssl)
            
            if response.status_code == 401:
                logger.warning(f"LDAP auth failed for {auth_login}: 401")
                return AuthResult(False, 'Неверный логин или пароль', method='ldap')
            
            if response.status_code == 400:
                logger.warning(f"LDAP auth failed for {auth_login}: 400 - {response.text[:200]}")
                return AuthResult(False, 'Ошибка аутентификации', method='ldap')
            
            response.raise_for_status()
            result = response.json()
            
            if 'session_token' in result:
                logger.info(f"LDAP auth success for {auth_login}")
                return AuthResult(
                    success=True,
                    message='Успешный вход',
                    username=auth_login,
                    method='ldap'
                )
            else:
                logger.error(f"No session_token in response: {result}")
                return AuthResult(False, 'Ошибка сервера', method='ldap')
                
        except requests.exceptions.RequestException as e:
            logger.error(f"LDAP auth error: {e}")
            return AuthResult(False, f'Ошибка подключения: {e}', method='ldap')
        except Exception as e:
            logger.error(f"Unexpected auth error: {e}")
            return AuthResult(False, f'Ошибка: {e}', method='ldap')