#!/usr/bin/env python3
import os

class Config:
    def __init__(self):
        # СНАЧАЛА загружаем .env файл
        self.load_env_file()
        
        # ПОТОМ читаем переменные
        self.BOT_TOKEN = os.getenv('BOT_TOKEN')
        self.ADMIN_ID = int(os.getenv('ADMIN_ID', 0))
        
        # GROUP_ID с проверкой
        group_id_str = os.getenv('GROUP_ID')
        if group_id_str:
            try:
                self.GROUP_ID = int(group_id_str)
            except ValueError:
                raise ValueError(f"GROUP_ID должен быть числом: {group_id_str}")
        else:
            raise ValueError("GROUP_ID не установлен в .env файле")
            
        self.TARGET_CHAT = os.getenv('TARGET_CHAT', '@vladchat12')
        self.CHANNELS = ['@vlad_truck', '@test_channel']
        
    def load_env_file(self):
        """Загружает переменные из .env файла в os.environ"""
        env_file = '.env'
        if os.path.exists(env_file):
            print(f"📁 Загружаю {env_file}")
            with open(env_file, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    # Пропускаем пустые строки и комментарии
                    if not line or line.startswith('#'):
                        continue
                    # Проверяем формат KEY=VALUE
                    if '=' not in line:
                        print(f"⚠️ Строка {line_num}: неверный формат: {line}")
                        continue
                    # Разбиваем на ключ и значение
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Убираем кавычки если есть
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                    
                    # Устанавливаем переменную окружения
                    os.environ[key] = value
                    print(f"✅ {key} = {value[:10]}...")
        else:
            print(f"❌ Файл {env_file} не найден")
        
    def validate(self):
        """Проверка конфигурации"""
        if not self.BOT_TOKEN:
            raise ValueError("BOT_TOKEN не установлен")
        if not self.ADMIN_ID:
            raise ValueError("ADMIN_ID не установлен")
            
        print(f"✅ BOT_TOKEN: {self.BOT_TOKEN[:10]}...{self.BOT_TOKEN[-4:]}")
        print(f"✅ ADMIN_ID: {self.ADMIN_ID}")
        print(f"✅ GROUP_ID: {self.GROUP_ID}")
        print(f"✅ КАНАЛОВ: {len(self.CHANNELS)}")
