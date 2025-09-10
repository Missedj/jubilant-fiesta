import asyncio
import logging
import os
import sys
import re
import json
from datetime import datetime
from typing import List, Dict, Optional

try:
    from bs4 import BeautifulSoup
    import aiohttp
except ImportError as e:
    print(f"❌ Недостает зависимостей: {e}")
    sys.exit(1)

try:
    from telegram.ext import Application, CommandHandler, CallbackQueryHandler
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.constants import ParseMode
except ImportError as e:
    print(f"❌ Ошибка импорта Telegram: {e}")
    sys.exit(1)

from config_simple import Config

# Логирование
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/fixed_copier.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class SimpleScraper:
    def __init__(self):
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
    async def get_test_posts(self, channel_username: str, count: int = 5) -> List[Dict]:
        """Тестовая функция - генерируем несколько тестовых постов"""
        logger.info(f"🧪 ТЕСТОВЫЙ РЕЖИМ: генерируем {count} тестовых постов для {channel_username}")
        
        test_posts = []
        for i in range(1, count + 1):
            post = {
                'id': i,
                'text': f"""🚗 ТЕСТОВЫЙ ПОСТ #{i}

Toyota Camry 2024 - новое поколение популярного седана
💰 Цена: 2.5 млн рублей
⚡ Гибридная силовая установка
🏎️ Мощность: 215 л.с.
🛡️ Полный пакет безопасности Toyota Safety Sense

Отличный вариант для семьи и бизнеса!""",
                'channel': channel_username,
                'date': datetime.now().isoformat(),
                'url': f"https://t.me/{channel_username.replace('@', '')}/{i}",
                'length': 200
            }
            test_posts.append(post)
            
        logger.info(f"✅ Сгенерировано {len(test_posts)} тестовых постов")
        return test_posts

class SimpleFormatter:
    def format_post(self, post_data: Dict, post_number: int, total_posts: int) -> str:
        """Простое красивое оформление БЕЗ Markdown"""
        original_text = post_data.get('text', '')
        channel = post_data.get('channel', 'Unknown')
        
        # Простой заголовок БЕЗ markdown
        header = f"🚗 ПОСТ #{post_number} из {total_posts}\n"
        header += "🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸\n\n"
        
        # Основной текст
        formatted_text = original_text
        
        # Подвал БЕЗ markdown
        footer = f"\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        footer += f"\n📺 Источник: {channel}"
        footer += f"\n⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
        footer += f"\n📊 Прогресс: {post_number}/{total_posts}"
        
        return header + formatted_text + footer

class FixedCopier:
    def __init__(self):
        self.config = Config()
        self.config.validate()
        
        # Используем тестовый скрапер
        self.scraper = SimpleScraper()
        self.formatter = SimpleFormatter()
        
        # Хранилище
        self.copied_posts = []
        
        logger.info("🔧 Fixed Copier запущен")
        
    async def start_command(self, update, context):
        """Команда /start - БЕЗ Markdown для избежания ошибок"""
        logger.info(f"📝 Команда /start от пользователя {update.effective_user.id}")
        
        if update.effective_user.id != self.config.ADMIN_ID:
            await update.message.reply_text("❌ Доступ запрещен")
            return
            
        # Проверяем GROUP_ID
        try:
            group_id = self.config.GROUP_ID
            group_status = f"✅ GROUP_ID: {group_id}"
        except Exception as e:
            group_status = f"❌ GROUP_ID ошибка: {e}"
            
        # Простой текст БЕЗ markdown для избежания ошибок парсинга
        welcome_text = f"""🔧 FIXED COPIER

📊 СТАТУС:
▫️ Время: {datetime.now().strftime('%H:%M:%S')}
▫️ Admin ID: {self.config.ADMIN_ID}
▫️ {group_status}
▫️ Скопированных постов: {len(self.copied_posts)}

🚀 КОМАНДЫ:
/start - Статус
/test_copy - Тестовое копирование 5 постов
/debug - Отладочная информация
/chatid - Узнать ID текущего чата"""
        
        # Отправляем БЕЗ parse_mode
        await update.message.reply_text(welcome_text)
        
    async def chatid_command(self, update, context):
        """Команда для получения ID чата"""
        chat_id = update.effective_chat.id
        chat_type = update.effective_chat.type
        chat_title = update.effective_chat.title or "Приватный чат"
        
        chatid_text = f"""📋 ИНФОРМАЦИЯ О ЧАТЕ:

ID: {chat_id}
Тип: {chat_type}
Название: {chat_title}

Скопируйте ID: {chat_id}"""
        
        await update.message.reply_text(chatid_text)
        
    async def test_copy_command(self, update, context):
        """ТЕСТОВАЯ команда копирования"""
        logger.info(f"🧪 Команда /test_copy от пользователя {update.effective_user.id}")
        
        if update.effective_user.id != self.config.ADMIN_ID:
            logger.warning(f"❌ Доступ запрещен для пользователя {update.effective_user.id}")
            await update.message.reply_text("❌ Доступ запрещен")
            return
            
        # Проверяем GROUP_ID
        try:
            group_id = self.config.GROUP_ID
            logger.info(f"✅ GROUP_ID получен: {group_id}")
        except Exception as e:
            logger.error(f"❌ Ошибка GROUP_ID: {e}")
            await update.message.reply_text(f"❌ ОШИБКА GROUP_ID:\n{str(e)}")
            return
            
        status_msg = await update.message.reply_text(
            "🧪 ТЕСТОВОЕ КОПИРОВАНИЕ\n\nГенерирую 5 тестовых постов..."
        )
        
        try:
            # Генерируем тестовые посты
            logger.info("🧪 Генерируем тестовые посты")
            posts = await self.scraper.get_test_posts('@test_channel', 5)
            logger.info(f"✅ Получено {len(posts)} тестовых постов")
            
            await status_msg.edit_text(
                f"🧪 ТЕСТОВЫЕ ПОСТЫ ГОТОВЫ\n\nНачинаю копирование в группу {group_id}..."
            )
            
            # Копируем посты
            copied_count = 0
            for i, post in enumerate(posts, 1):
                try:
                    logger.info(f"📤 Копирую пост #{i}")
                    
                    # Форматируем БЕЗ markdown
                    formatted_text = self.formatter.format_post(post, i, len(posts))
                    
                    # Создаем кнопки
                    keyboard = InlineKeyboardMarkup([
                        [
                            InlineKeyboardButton("🔥 Интересно", callback_data=f"test_{i}"),
                            InlineKeyboardButton("📞 Связаться", callback_data=f"contact_{i}")
                        ]
                    ])
                    
                    # Отправляем в группу БЕЗ parse_mode
                    await context.bot.send_message(
                        chat_id=group_id,
                        text=formatted_text,
                        reply_markup=keyboard
                    )
                    
                    copied_count += 1
                    logger.info(f"✅ Пост #{i} скопирован успешно")
                    
                    # Пауза
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    logger.error(f"❌ Ошибка копирования поста #{i}: {e}")
                    continue
                    
            # Отчет
            final_report = f"""🎉 ТЕСТОВОЕ КОПИРОВАНИЕ ЗАВЕРШЕНО

📊 РЕЗУЛЬТАТЫ:
▫️ Запланировано: {len(posts)}
▫️ Скопировано: {copied_count}
▫️ Группа: {group_id}

{'✅ ВСЕ РАБОТАЕТ!' if copied_count == len(posts) else '⚠️ Есть ошибки'}"""
            
            await status_msg.edit_text(final_report)
            
        except Exception as e:
            logger.error(f"❌ Критическая ошибка тестового копирования: {e}")
            await status_msg.edit_text(
                f"❌ КРИТИЧЕСКАЯ ОШИБКА\n\n{str(e)[:200]}"
            )
            
    async def debug_command(self, update, context):
        """Отладочная информация"""
        logger.info(f"🐛 Команда /debug от пользователя {update.effective_user.id}")
        
        if update.effective_user.id != self.config.ADMIN_ID:
            return
            
        # Собираем отладочную информацию
        debug_info = f"""🐛 ОТЛАДОЧНАЯ ИНФОРМАЦИЯ

🔧 КОНФИГУРАЦИЯ:
▫️ Admin ID: {self.config.ADMIN_ID}
▫️ Bot Token: {'✅ Установлен' if hasattr(self.config, 'BOT_TOKEN') else '❌ НЕ УСТАНОВЛЕН'}

📁 ФАЙЛЫ:
▫️ .env файл: {'✅ Существует' if os.path.exists('.env') else '❌ НЕ НАЙДЕН'}
▫️ config_simple.py: {'✅ Существует' if os.path.exists('config_simple.py') else '❌ НЕ НАЙДЕН'}

🗂️ ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ:"""
        
        # Проверяем переменные
        env_vars = ['BOT_TOKEN', 'ADMIN_ID', 'GROUP_ID']
        for var in env_vars:
            value = os.getenv(var)
            if value:
                # Скрываем токен
                if var == 'BOT_TOKEN':
                    display_value = f"{value[:10]}...{value[-4:]}"
                else:
                    display_value = value
                debug_info += f"\n▫️ {var}: ✅ {display_value}"
            else:
                debug_info += f"\n▫️ {var}: ❌ НЕ УСТАНОВЛЕН"
                
        # Проверяем GROUP_ID отдельно
        try:
            group_id = self.config.GROUP_ID
            debug_info += f"\n\n✅ GROUP_ID успешно получен: {group_id}"
        except Exception as e:
            debug_info += f"\n\n❌ ОШИБКА GROUP_ID: {str(e)}"
            
        await update.message.reply_text(debug_info)
        
    async def handle_callback(self, update, context):
        """Обработка кнопок"""
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        username = user.username or f"user_{user.id}"
        
        logger.info(f"👆 Клик от {username}: {query.data}")
        
        await query.edit_message_text(
            text=f"{query.message.text}\n\n➡️ @{username} нажал кнопку!"
        )
        
    def setup_handlers(self, application):
        """Настройка обработчиков"""
        logger.info("🔧 Настраиваю обработчики команд")
        
        application.add_handler(CommandHandler("start", self.start_command))
        application.add_handler(CommandHandler("test_copy", self.test_copy_command))
        application.add_handler(CommandHandler("debug", self.debug_command))
        application.add_handler(CommandHandler("chatid", self.chatid_command))
        
        application.add_handler(CallbackQueryHandler(self.handle_callback))
        
        logger.info("✅ Обработчики настроены")
        
    def run(self):
        """Запуск бота"""
        logger.info("🚀 Запускаю Fixed Copier")
        
        application = Application.builder().token(self.config.BOT_TOKEN).build()
        self.setup_handlers(application)
        
        logger.info("✅ Fixed Copier готов к работе!")
        application.run_polling(drop_pending_updates=True)

def main():
    try:
        copier = FixedCopier()
        copier.run()
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()