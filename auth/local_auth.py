# auth/local_auth.py — Локальная аутентификация GLPI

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

class LocalAuthProvider(AuthProvider):
    """Провайдер локальной аутентификации GLPI"""
    
    @property
    def name(self) -> str:
        return 'Локальная учётка GLPI'
    
    @property
    def method_id(self) -> str:
        return 'local'
    
    def is_available(self) -> bool:
        return self.config.local_auth_enabled
    
    def get_description(self) -> str:
        return 'Учётная запись GLPI (без домена)'
    
    def authenticate(self, username: str, password: str) -> AuthResult:
        """Аутентификация через локальную учётку GLPI"""
        if not username or not password:
            return AuthResult(False, 'Введите логин и пароль')
        
        # Для локальной аутентификации используем логин как есть
        auth_login = username
        
        try:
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
                logger.warning(f"Local auth failed for {auth_login}: 401")
                return AuthResult(False, 'Неверный логин или пароль', method='local')
            
            if response.status_code == 400:
                logger.warning(f"Local auth failed for {auth_login}: 400 - {response.text[:200]}")
                return AuthResult(False, 'Ошибка аутентификации', method='local')
            
            response.raise_for_status()
            result = response.json()
            
            if 'session_token' in result:
                logger.info(f"Local auth success for {auth_login}")
                return AuthResult(
                    success=True,
                    message='Успешный вход',
                    username=auth_login,
                    method='local'
                )
            else:
                logger.error(f"No session_token in response: {result}")
                return AuthResult(False, 'Ошибка сервера', method='local')
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Local auth error: {e}")
            return AuthResult(False, f'Ошибка подключения: {e}', method='local')
        except Exception as e:
            logger.error(f"Unexpected auth error: {e}")
            return AuthResult(False, f'Ошибка: {e}', method='local')