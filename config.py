import os
from pathlib import Path

# Явно загружаем .env файл
env_path = Path('.') / '.env'
if env_path.exists():
    from dotenv import load_dotenv
    load_dotenv(env_path)
    print(f"✅ Загружен .env файл: {env_path.absolute()}")
else:
    print(f"⚠️ .env файл не найден: {env_path.absolute()}")

class Config:
    # Telegram Bot API - читаем из переменных окружения
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    
    # ID администратора
    ADMIN_ID_STR = os.getenv('ADMIN_ID')
    ADMIN_ID = int(ADMIN_ID_STR) if ADMIN_ID_STR else None
    
    # Целевой чат для публикации
    TARGET_CHAT = os.getenv('TARGET_CHAT', '@vladchat12')
    
    # Настройки сканирования
    SCAN_INTERVAL = int(os.getenv('SCAN_INTERVAL', '1800'))  # 30 минут
    MIN_SCORE_THRESHOLD = int(os.getenv('MIN_SCORE_THRESHOLD', '6'))
    
    # Каналы для мониторинга
    MONITORED_CHANNELS = [
        {
            'username': '@vlad_truck',
            'name': 'Vlad Truck',
            'limit': 20,
            'priority': 'high'
        }
    ]
    
    # CTA кнопки по умолчанию
    DEFAULT_CTA_BUTTONS = [
        {'text': '🚗 Заказать авто', 'url': 'https://t.me/manager'},
        {'text': '💬 Консультация', 'url': 'https://t.me/support'},
        {'text': '⭐ Отзывы', 'url': 'https://t.me/reviews'}
    ]
    
    # Настройки веб-скрапинга
    SCRAPER_SETTINGS = {
        'min_delay': 3,
        'max_delay': 8,
        'max_retries': 3,
        'timeout': 30
    }
    
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'scraper_bot.db')
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/bot.log')
    ENABLE_AUTO_SCAN = True
    
    @classmethod
    def validate(cls):
        print("🔍 Проверка конфигурации...")
        print(f"BOT_TOKEN: {'✅ Установлен' if cls.BOT_TOKEN else '❌ Не установлен'}")
        print(f"ADMIN_ID: {cls.ADMIN_ID if cls.ADMIN_ID else '❌ Не установлен'}")
        print(f"TARGET_CHAT: {cls.TARGET_CHAT}")
        
        if not cls.BOT_TOKEN:
            raise ValueError("❌ Необходимо установить BOT_TOKEN в .env файле!")
        if not cls.ADMIN_ID:
            raise ValueError("❌ Необходимо установить ADMIN_ID в .env файле!")
        
        print("✅ Конфигурация валидна!")
        return True
    
    @classmethod
    def show_config(cls):
        """Показать текущую конфигурацию (без токена)"""
        print("\n📋 Текущая конфигурация:")
        print(f"BOT_TOKEN: {cls.BOT_TOKEN[:10]}...{cls.BOT_TOKEN[-5:] if cls.BOT_TOKEN else 'НЕ УСТАНОВЛЕН'}")
        print(f"ADMIN_ID: {cls.ADMIN_ID}")
        print(f"TARGET_CHAT: {cls.TARGET_CHAT}")
        print(f"SCAN_INTERVAL: {cls.SCAN_INTERVAL} сек")
        print(f"MIN_SCORE_THRESHOLD: {cls.MIN_SCORE_THRESHOLD}")
        print(f"DATABASE_PATH: {cls.DATABASE_PATH}")
