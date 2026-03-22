# auth/manager.py — Менеджер провайдеров аутентификации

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

import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
from .base import AuthProvider, AuthResult
from .ldap_auth import LDAPAuthProvider
from .local_auth import LocalAuthProvider

logger = logging.getLogger(__name__)

class AuthManager:
    """Менеджер методов аутентификации"""
    
    def __init__(self, config):
        self.config = config
        self.providers: Dict[str, AuthProvider] = {}
        self.priority_list: List[str] = []
        self.last_choice: Optional[str] = None
        
        self._init_providers()
        self._load_last_choice()
    
    def _init_providers(self):
        """Инициализация провайдеров из конфига"""
        # Создаём провайдеры
        all_providers = {
            'ldap': LDAPAuthProvider(self.config),
            'local': LocalAuthProvider(self.config)
        }
        
        # Фильтруем по настройкам
        allowed_methods = self.config.auth_methods
        
        for method_id in allowed_methods:
            if method_id in all_providers:
                provider = all_providers[method_id]
                if provider.is_available():
                    self.providers[method_id] = provider
                    logger.debug(f"Provider {method_id} registered")
        
        # Устанавливаем приоритет
        self.priority_list = allowed_methods
        
        logger.info(f"Auth managers initialized: {list(self.providers.keys())}")
    
    def _get_cache_file(self) -> Path:
        """Получение пути к файлу кэша"""
        if not self.config.cache_enabled:
            return None
        
        cache_dir = self.config.cache_path
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir / 'last_auth_method.json'
    
    def _load_last_choice(self):
        """Загрузка последнего выбора пользователя"""
        if not self.config.remember_auth_choice:
            return
        
        cache_file = self._get_cache_file()
        if cache_file and cache_file.exists():
            try:
                data = json.loads(cache_file.read_text(encoding='utf-8'))
                method = data.get('method')
                if method and method in self.providers:
                    self.last_choice = method
                    logger.debug(f"Loaded last auth method: {method}")
            except Exception as e:
                logger.debug(f"Failed to load last auth method: {e}")
    
    def _save_last_choice(self, method: str):
        """Сохранение последнего выбора пользователя"""
        if not self.config.remember_auth_choice:
            return
        
        cache_file = self._get_cache_file()
        if cache_file:
            try:
                cache_file.write_text(json.dumps({'method': method}), encoding='utf-8')
                logger.debug(f"Saved last auth method: {method}")
            except Exception as e:
                logger.debug(f"Failed to save last auth method: {e}")
    
    def get_default_provider(self) -> Optional[AuthProvider]:
        """Получение провайдера по умолчанию"""
        # Сначала пробуем последний выбор пользователя
        if self.last_choice and self.last_choice in self.providers:
            return self.providers[self.last_choice]
        
        # Затем приоритетный из конфига
        default_method = self.config.default_auth_method
        if default_method in self.providers:
            return self.providers[default_method]
        
        # Или первый доступный
        if self.providers:
            return list(self.providers.values())[0]
        
        return None
    
    def get_provider(self, method_id: str) -> Optional[AuthProvider]:
        """Получение провайдера по ID"""
        return self.providers.get(method_id)
    
    def get_available_methods(self) -> List[Dict]:
        """Получение списка доступных методов для UI"""
        methods = []
        for method_id in self.priority_list:
            if method_id in self.providers:
                provider = self.providers[method_id]
                methods.append({
                    'id': method_id,
                    'name': provider.name,
                    'description': provider.get_description(),
                    'default': method_id == self.config.default_auth_method
                })
        return methods
    
    def authenticate(self, method_id: str, username: str, password: str) -> AuthResult:
        """Выполнение аутентификации через указанный метод"""
        provider = self.get_provider(method_id)
        if not provider:
            return AuthResult(False, f'Метод аутентификации недоступен: {method_id}')
        
        result = provider.authenticate(username, password)
        
        if result.success:
            self._save_last_choice(method_id)
            self.last_choice = method_id
        
        return result
    
    def set_default_method(self, method_id: str):
        """Установка метода по умолчанию"""
        if method_id in self.providers:
            self.last_choice = method_id
            self._save_last_choice(method_id)
            logger.info(f"Default auth method set to: {method_id}")