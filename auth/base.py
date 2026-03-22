# auth/base.py — Базовый класс провайдера аутентификации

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

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

@dataclass
class AuthResult:
    """Результат аутентификации"""
    success: bool
    message: str
    user_id: Optional[int] = None
    username: Optional[str] = None
    method: Optional[str] = None

class AuthProvider(ABC):
    """Базовый класс провайдера аутентификации"""
    
    def __init__(self, config):
        self.config = config
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Человекочитаемое имя метода"""
        pass
    
    @property
    @abstractmethod
    def method_id(self) -> str:
        """Идентификатор метода (для конфига)"""
        pass
    
    @abstractmethod
    def authenticate(self, username: str, password: str) -> AuthResult:
        """
        Выполнение аутентификации
        :param username: Логин пользователя
        :param password: Пароль
        :return: AuthResult с результатом
        """
        pass
    
    def is_available(self) -> bool:
        """Проверка доступности метода"""
        return True
    
    def get_description(self) -> str:
        """Описание метода для UI"""
        return self.name