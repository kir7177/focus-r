# config.py — Загрузчик конфигурации (Версия 2.0)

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

import os
import configparser
from pathlib import Path
from urllib.parse import urlparse, urljoin

class Config:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load()
        return cls._instance
    
    def _load(self):
        self.config = configparser.ConfigParser()
        config_path = Path(__file__).parent / 'settings.conf'
        
        if not config_path.exists():
            raise FileNotFoundError(f"Файл настроек не найден: {config_path}")
        
        self.config.read(config_path, encoding='utf-8')
    
    def get(self, section, key, fallback=None):
        try:
            return self.config.get(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def getboolean(self, section, key, fallback=False):
        try:
            return self.config.getboolean(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def getint(self, section, key, fallback=0):
        try:
            return self.config.getint(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def get_list(self, section, key, fallback=None):
        if fallback is None:
            fallback = []
        try:
            value = self.config.get(section, key)
            return [item.strip() for item in value.split(',') if item.strip()]
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    @property
    def glpi_base_url(self):
        url = self.get('glpi', 'url', '').rstrip('/')
        if url.endswith('/apirest.php'):
            url = url[:-len('/apirest.php')].rstrip('/')
        return url
    
    @property
    def glpi_api_url(self):
        return urljoin(self.glpi_base_url + '/', 'apirest.php')
    
    @property
    def app_token(self):
        return self.get('glpi', 'app_token')
    
    @property
    def verify_ssl(self):
        return self.getboolean('glpi', 'verify_ssl', fallback=False)
    
    # Auth settings
    @property
    def auth_methods(self):
        return self.get_list('auth', 'methods', ['ldap'])
    
    @property
    def default_auth_method(self):
        return self.get('auth', 'default_method', 'ldap')
    
    @property
    def allow_auth_switch(self):
        return self.getboolean('auth', 'allow_switch', fallback=True)
    
    @property
    def remember_auth_choice(self):
        return self.getboolean('auth', 'remember_choice', fallback=True)
    
    @property
    def cache_enabled(self):
        return self.getboolean('cache', 'enabled', fallback=True)
    
    @property
    def cache_path(self):
        path = self.get('cache', 'path', fallback='~/.servicedesk')
        return Path(path).expanduser()
    
    @property
    def session_ttl(self):
        return self.getint('cache', 'session_ttl', fallback=3600)
    
    # LDAP settings
    @property
    def ldap_domain(self):
        return self.get('ldap', 'domain')
    
    @property
    def ldap_servers(self):
        return self.get_list('ldap', 'servers')
    
    @property
    def ldap_base_dn(self):
        return self.get('ldap', 'base_dn')
    
    @property
    def ldap_auto_login(self):
        return self.getboolean('ldap', 'auto_login_username', fallback=True)
    
    # Local auth settings
    @property
    def local_auth_enabled(self):
        return self.getboolean('local', 'enabled', fallback=True)
    
    # UI settings
    @property
    def minimize_to_tray(self):
        return self.getboolean('ui', 'minimize_to_tray', fallback=True)
    
    @property
    def check_interval(self):
        return self.getint('ui', 'check_interval', fallback=60)
    
    @property
    def window_width(self):
        return self.getint('ui', 'window_width', fallback=900)
    
    @property
    def window_height(self):
        return self.getint('ui', 'window_height', fallback=600)
    
    # Notifications
    @property
    def notifications_enabled(self):
        return self.getboolean('notifications', 'enabled', fallback=True)
    
    # Branding
    @property
    def icons_dir(self):
        return Path(__file__).parent / 'icons'
    
    @property
    def logo_path(self):
        path = self.icons_dir / 'logo.png'
        return path if path.exists() else None
    
    @property
    def tray_icon_path(self):
        path = self.icons_dir / 'tray.png'
        return path if path.exists() else None
    
    @property
    def tray_attention_path(self):
        path = self.icons_dir / 'tray_attention.png'
        return path if path.exists() else None