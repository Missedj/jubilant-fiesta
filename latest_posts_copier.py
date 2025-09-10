#!/usr/bin/env python3
"""
LATEST POSTS COPIER - Копирование 200 последних постов из канала в группу
Красивое оформление + отслеживание кликов по кнопкам
"""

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
        logging.FileHandler('logs/latest_posts_copier.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class LatestPostsScraper:
    def __init__(self):
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
    async def get_latest_posts(self, channel_username: str, target_count: int = 200) -> List[Dict]:
        """Получение последних постов из канала"""
        posts = []
        channel_clean = channel_username.replace('@', '')
        
        logger.info(f"📥 ПОЛУЧЕНИЕ {target_count} ПОСЛЕДНИХ ПОСТОВ: {channel_username}")
        
        try:
            import random
            headers = {
                'User-Agent': random.choice(self.user_agents),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8'
            }
            
            timeout = aiohttp.ClientTimeout(total=60)
            
            async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
                # Начинаем с самой первой страницы (последние посты)
                base_url = f"https://t.me/s/{channel_clean}"
                
                logger.info(f"🔍 Получаем последние посты с: {base_url}")
                
                # Сначала получаем самые новые посты
                async with session.get(base_url) as response:
                    if response.status == 200:
                        html = await response.text()
                        first_batch = self._parse_posts_from_html(html, channel_clean)
                        
                        if first_batch:
                            posts.extend(first_batch)
                            logger.info(f"📄 Первая страница: получено {len(first_batch)} постов")
                            
                            # Находим ID самого старого поста на странице
                            min_post_id = min(post.get('id', 999999) for post in first_batch)
                            logger.info(f"🔢 Минимальный ID на странице: {min_post_id}")
                            
                            # Теперь идем в глубь истории
                            current_min_id = min_post_id
                            page_num = 2
                            
                            while len(posts) < target_count and page_num <= 20:  # Максимум 20 страниц
                                # Запрашиваем более старые посты
                                paginated_url = f"{base_url}?before={current_min_id}"
                                logger.info(f"📄 Страница {page_num}: {paginated_url}")
                                
                                try:
                                    async with session.get(paginated_url) as page_response:
                                        if page_response.status == 200:
                                            page_html = await page_response.text()
                                            page_posts = self._parse_posts_from_html(page_html, channel_clean)
                                            
                                            if page_posts:
                                                # Фильтруем дубликаты по ID
                                                existing_ids = {post.get('id') for post in posts}
                                                new_posts = [p for p in page_posts if p.get('id') not in existing_ids]
                                                
                                                if new_posts:
                                                    posts.extend(new_posts)
                                                    current_min_id = min(post.get('id', current_min_id) for post in new_posts)
                                                    logger.info(f"📄 Страница {page_num}: +{len(new_posts)} новых постов (всего: {len(posts)})")
                                                else:
                                                    logger.info(f"📄 Страница {page_num}: только дубликаты")
                                                    break
                                            else:
                                                logger.info(f"📄 Страница {page_num}: постов не найдено - конец")
                                                break
                                        else:
                                            logger.warning(f"❌ Страница {page_num}: HTTP {page_response.status}")
                                            break
                                            
                                except Exception as e:
                                    logger.warning(f"⚠️ Ошибка страницы {page_num}: {e}")
                                    break
                                    
                                page_num += 1
                                await asyncio.sleep(random.uniform(2, 4))  # Пауза между запросами
                                
        except Exception as e:
            logger.error(f"❌ Ошибка получения постов: {e}")
            
        # Сортируем посты по ID в убывающем порядке (от новых к старым)
        posts.sort(key=lambda x: x.get('id', 0), reverse=True)
        
        # Берем ровно target_count последних постов
        latest_posts = posts[:target_count]
        
        logger.info(f"✅ Итого получено: {len(latest_posts)} из {target_count} последних постов")
        return latest_posts
        
    def _parse_posts_from_html(self, html: str, channel: str) -> List[Dict]:
        """Парсинг постов из HTML"""
        posts = []
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Ищем все возможные контейнеры постов
            post_selectors = [
                'div.tgme_widget_message',
                'div.tgme_widget_message_wrap',
                'div.js-widget_message'
            ]
            
            message_elements = []
            for selector in post_selectors:
                elements = soup.select(selector)
                if elements:
                    message_elements.extend(elements)
                    break
                    
            logger.info(f"🔍 Найдено элементов постов: {len(message_elements)}")
            
            for element in message_elements:
                try:
                    post_data = self._extract_post_data(element, channel)
                    if post_data and len(post_data.get('text', '')) > 30:  # Минимум 30 символов
                        posts.append(post_data)
                except Exception as e:
                    logger.debug(f"⚠️ Ошибка извлечения поста: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"❌ Ошибка парсинга HTML: {e}")
            
        return posts
        
    def _extract_post_data(self, element, channel: str) -> Optional[Dict]:
        """Извлечение данных поста"""
        try:
            # Извлекаем текст поста
            text_selectors = [
                '.tgme_widget_message_text',
                '.js-message_text',
                'div.tgme_widget_message_text'
            ]
            
            text = ""
            for selector in text_selectors:
                text_elem = element.select_one(selector)
                if text_elem:
                    text = text_elem.get_text(separator='\n', strip=True)
                    break
                    
            if not text:
                # Fallback - весь текст элемента
                text = element.get_text(separator='\n', strip=True)
                
            text = self._clean_text(text)
            
            if len(text) < 30:
                return None
                
            # Извлекаем ID поста из ссылки
            post_id = None
            links = element.find_all('a', href=True)
            for link in links:
                href = link.get('href', '')
                if href and f't.me/{channel}/' in href or f't.me/s/{channel}/' in href:
                    try:
                        post_id = int(href.split('/')[-1])
                        break
                    except (ValueError, IndexError):
                        continue
                        
            if not post_id:
                # Генерируем ID на основе хеша текста
                import hashlib
                post_id = int(hashlib.md5(text[:100].encode()).hexdigest()[:8], 16) % 1000000
                
            # Извлекаем дату (если есть)
            date_elem = element.select_one('.tgme_widget_message_date')
            date_str = None
            if date_elem:
                date_str = date_elem.get('datetime') or date_elem.get_text(strip=True)
                
            return {
                'id': post_id,
                'text': text,
                'channel': f"@{channel}",
                'date': date_str,
                'url': f"https://t.me/{channel}/{post_id}",
                'length': len(text)
            }
            
        except Exception as e:
            logger.debug(f"⚠️ Ошибка извлечения данных поста: {e}")
            return None
            
    def _clean_text(self, text: str) -> str:
        """Очистка текста от служебных элементов"""
        if not text:
            return ""
            
        # Удаляем служебные фразы Telegram
        cleanup_patterns = [
            'View in Telegram',
            'Просмотреть в Telegram',
            'Subscribe to',
            'Forward from',
            'Forwarded from'
        ]
        
        for pattern in cleanup_patterns:
            text = text.replace(pattern, '')
            
        # Нормализуем пробелы
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

class VisualPostFormatter:
    def __init__(self):
        # Эмодзи для разных брендов
        self.brand_emojis = {
            'toyota': '🇯🇵 🚗',
            'honda': '🇯🇵 🏎️', 
            'nissan': '🇯🇵 🚙',
            'mazda': '🇯🇵 ⚡',
            'subaru': '🇯🇵 🏔️',
            'lexus': '👑 💎',
            'infiniti': '💫 ⭐',
            'hyundai': '🇰🇷 🚗',
            'kia': '🇰🇷 🔥',
            'genesis': '👑 🇰🇷',
            'bmw': '🇩🇪 🏎️',
            'mercedes': '⭐ 👑',
            'audi': '🔷 🇩🇪',
            'haval': '🇨🇳 🚙',
            'geely': '🇨🇳 🚗',
            'byd': '🔋 ⚡',
            'chery': '🇨🇳 💫'
        }
        
    def format_post(self, post_data: Dict, post_number: int, total_posts: int) -> str:
        """Красивое визуальное оформление поста"""
        original_text = post_data.get('text', '')
        channel = post_data.get('channel', 'Unknown')
        
        # Детектим бренд
        brand_info = self._detect_brand(original_text)
        
        # Создаем красивый заголовок
        header = f"{brand_info} **ПОСТ #{post_number}** из **{total_posts}**\n"
        header += "🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸🔸\n\n"
        
        # Обрабатываем основной текст
        formatted_text = self._enhance_text(original_text)
        
        # Красивый подвал
        footer = f"\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        footer += f"\n📺 **Источник:** {channel}"
        footer += f"\n⏰ **Время:** {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        footer += f"\n📊 **Прогресс:** {post_number}/{total_posts} постов"
        footer += f"\n🔗 **Ссылка:** {post_data.get('url', 'N/A')}"
        
        return header + formatted_text + footer
        
    def _detect_brand(self, text: str) -> str:
        """Детекция бренда автомобиля"""
        text_lower = text.lower()
        
        for brand, emoji in self.brand_emojis.items():
            if brand in text_lower:
                return f"{emoji} **{brand.upper()}**"
                
        # Если бренд не найден
        if any(word in text_lower for word in ['электр', 'hybrid', 'ev']):
            return "⚡ 🔋 **ЭЛЕКТРО**"
        elif any(word in text_lower for word in ['suv', 'кроссовер']):
            return "🚙 **SUV**"
        elif any(word in text_lower for word in ['премиум', 'люкс']):
            return "💎 **ПРЕМИУМ**"
        else:
            return "🚗 **АВТО**"
            
    def _enhance_text(self, text: str) -> str:
        """Улучшение визуального оформления текста"""
        if not text:
            return ""
            
        # Добавляем эмодзи к ключевым словам
        enhancements = {
            r'\bцена\b': '💰 цена',
            r'\bстоимость\b': '💰 стоимость',
            r'\bновый\b': '🆕 новый',
            r'\bновая\b': '🆕 новая',
            r'\bновое\b': '🆕 новое',
            r'\bпремиум\b': '💎 премиум',
            r'\bлюкс\b': '👑 люкс',
            r'\bэлектро\b': '⚡ электро',
            r'\bгибрид\b': '🔋 гибрид',
            r'\bскорость\b': '🏎️ скорость',
            r'\bмощность\b': '💪 мощность',
            r'\bкомфорт\b': '😌 комфорт',
            r'\bтехнологии\b': '🔬 технологии',
            r'\bдизайн\b': '🎨 дизайн'
        }
        
        enhanced_text = text
        for pattern, replacement in enhancements.items():
            enhanced_text = re.sub(pattern, replacement, enhanced_text, flags=re.IGNORECASE)
            
        return enhanced_text

class ClickTracker:
    def __init__(self):
        self.clicks_file = 'click_data.json'
        self.load_click_data()
        
    def load_click_data(self):
        """Загрузка данных кликов"""
        try:
            if os.path.exists(self.clicks_file):
                with open(self.clicks_file, 'r', encoding='utf-8') as f:
                    self.click_data = json.load(f)
            else:
                self.click_data = {}
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки данных кликов: {e}")
            self.click_data = {}
            
    def save_click_data(self):
        """Сохранение данных кликов"""
        try:
            with open(self.clicks_file, 'w', encoding='utf-8') as f:
                json.dump(self.click_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения данных кликов: {e}")
            
    def track_click(self, user_id: int, username: str, button_type: str, post_number: int):
        """Отслеживание клика"""
        click_id = f"{user_id}_{button_type}_{post_number}"
        
        self.click_data[click_id] = {
            'user_id': user_id,
            'username': username,
            'button_type': button_type,
            'post_number': post_number,
            'timestamp': datetime.now().isoformat(),
            'count': self.click_data.get(click_id, {}).get('count', 0) + 1
        }
        
        self.save_click_data()
        logger.info(f"👆 Клик: {username} нажал {button_type} на посте #{post_number}")
        
    def get_click_stats(self) -> str:
        """Получение статистики кликов"""
        if not self.click_data:
            return "📊 **СТАТИСТИКА КЛИКОВ**\nПока кликов нет"
            
        stats = "📊 **СТАТИСТИКА КЛИКОВ**\n\n"
        
        # Группируем по пользователям
        user_stats = {}
        for click_id, data in self.click_data.items():
            username = data['username']
            if username not in user_stats:
                user_stats[username] = {'total': 0, 'buttons': {}}
            user_stats[username]['total'] += data['count']
            button_type = data['button_type']
            user_stats[username]['buttons'][button_type] = user_stats[username]['buttons'].get(button_type, 0) + data['count']
            
        # Формируем отчет
        for username, data in sorted(user_stats.items(), key=lambda x: x[1]['total'], reverse=True):
            stats += f"👤 **{username}**: {data['total']} кликов\n"
            for button, count in data['buttons'].items():
                stats += f"   🔘 {button}: {count}\n"
            stats += "\n"
            
        return stats

class LatestPostsCopier:
    def __init__(self):
        self.config = Config()
        self.config.validate()
        
        self.scraper = LatestPostsScraper()
        self.formatter = VisualPostFormatter()
        self.click_tracker = ClickTracker()
        
        # Хранилище постов
        self.copied_posts = []
        
        logger.info("📋 Latest Posts Copier запущен")
        
    async def start_command(self, update, context):
        """Команда /start"""
        if update.effective_user.id != self.config.ADMIN_ID:
            await update.message.reply_text("❌ Доступ запрещен")
            return
            
        welcome_text = f"""📋 **LATEST POSTS COPIER**

🎯 **ОСНОВНАЯ ФУНКЦИЯ:**
Копирование 200 последних постов из канала в группу с красивым оформлением

✨ **ВОЗМОЖНОСТИ:**
• Визуальное оформление постов
• Кастомные кнопки с отслеживанием
• Статистика кликов пользователей
• Прогресс копирования

📊 **СТАТУС:**
Время: {datetime.now().strftime('%H:%M:%S')}
Скопированных постов: {len(self.copied_posts)}

🚀 **КОМАНДЫ:**
/start - Главное меню
/copy_vlad - Копировать 200 постов @vlad_truck
/copy_channel - Копировать из произвольного канала
/stats - Статистика кликов
/clear_stats - Очистить статистику"""
        
        await update.message.reply_text(welcome_text, parse_mode=ParseMode.MARKDOWN)
        
    async def copy_vlad_command(self, update, context):
        """Копирование постов из @vlad_truck"""
        if update.effective_user.id != self.config.ADMIN_ID:
            return
            
        await self._copy_posts_from_channel(update, '@vlad_truck', 200)
        
    async def _copy_posts_from_channel(self, update, channel_username: str, count: int):
        """Основная функция копирования постов"""
        
        status_msg = await update.message.reply_text(
            f"📥 **КОПИРОВАНИЕ ПОСТОВ**\n\n"
            f"📺 Канал: {channel_username}\n"
            f"📊 Цель: {count} последних постов\n"
            f"⏳ Получаем данные...",
            parse_mode=ParseMode.MARKDOWN
        )
        
        try:
            # Получаем последние посты
            start_time = datetime.now()
            posts = await self.scraper.get_latest_posts(channel_username, count)
            
            if not posts:
                await status_msg.edit_text(
                    f"❌ **ОШИБКА КОПИРОВАНИЯ**\n\n"
                    f"Не удалось получить посты из {channel_username}"
                )
                return
                
            await status_msg.edit_text(
                f"✅ **ПОЛУЧЕНО ПОСТОВ: {len(posts)}**\n\n"
                f"🚀 Начинаем копирование с красивым оформлением...",
                parse_mode=ParseMode.MARKDOWN
            )
            
            # Копируем посты по одному
            copied_count = 0
            failed_count = 0
            
            for i, post in enumerate(posts, 1):
                try:
                    # Форматируем пост
                    formatted_text = self.formatter.format_post(post, i, len(posts))
                    
                    # Создаем кнопки
                    keyboard = self._create_post_buttons(i)
                    
                    # Отправляем в группу
                    await context.bot.send_message(
                        chat_id=self.config.GROUP_ID,
                        text=formatted_text,
                        reply_markup=keyboard,
                        parse_mode=ParseMode.MARKDOWN,
                        disable_web_page_preview=False
                    )
                    
                    copied_count += 1
                    self.copied_posts.append({
                        'number': i,
                        'original': post,
                        'copied_at': datetime.now().isoformat()
                    })
                    
                    # Обновляем прогресс каждые 10 постов
                    if i % 10 == 0:
                        await status_msg.edit_text(
                            f"📤 **КОПИРОВАНИЕ В ПРОЦЕССЕ**\n\n"
                            f"✅ Скопировано: {copied_count}\n"
                            f"❌ Ошибок: {failed_count}\n"
                            f"📊 Прогресс: {i}/{len(posts)} ({i/len(posts)*100:.1f}%)",
                            parse_mode=ParseMode.MARKDOWN
                        )
                        
                    # Пауза между сообщениями
                    await asyncio.sleep(1.5)
                    
                except Exception as e:
                    failed_count += 1
                    logger.error(f"❌ Ошибка копирования поста #{i}: {e}")
                    continue
                    
            # Финальный отчет
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            final_report = f"""🎉 **КОПИРОВАНИЕ ЗАВЕРШЕНО!**

📊 **РЕЗУЛЬТАТЫ:**
▫️ Канал: {channel_username}
▫️ Получено постов: {len(posts)}
▫️ Успешно скопировано: {copied_count}
▫️ Ошибок: {failed_count}
▫️ Время выполнения: {duration:.1f} сек

✨ **ОФОРМЛЕНИЕ:**
▫️ Красивые заголовки
▫️ Эмодзи для брендов
▫️ Интерактивные кнопки
▫️ Отслеживание кликов

📈 **СЛЕДУЮЩИЕ ШАГИ:**
Посты отправлены в группу с кнопками.
Используйте /stats для просмотра статистики кликов."""
            
            await status_msg.edit_text(final_report, parse_mode=ParseMode.MARKDOWN)
            
        except Exception as e:
            logger.error(f"❌ Критическая ошибка копирования: {e}")
            await status_msg.edit_text(
                f"❌ **КРИТИЧЕСКАЯ ОШИБКА**\n\n"
                f"Ошибка: {str(e)[:200]}",
                parse_mode=ParseMode.MARKDOWN
            )
            
    def _create_post_buttons(self, post_number: int) -> InlineKeyboardMarkup:
        """Создание кнопок для поста"""
        keyboard = [
            [
                InlineKeyboardButton("🔥 Интересно", callback_data=f"interesting_{post_number}"),
                InlineKeyboardButton("💎 Премиум", callback_data=f"premium_{post_number}")
            ],
            [
                InlineKeyboardButton("📞 Связаться", callback_data=f"contact_{post_number}"),
                InlineKeyboardButton("📋 Сохранить", callback_data=f"save_{post_number}")
            ],
            [
                InlineKeyboardButton("📊 Статистика кликов", callback_data=f"stats_{post_number}")
            ]
        ]
        
        return InlineKeyboardMarkup(keyboard)
        
    async def handle_button_click(self, update, context):
        """Обработка нажатий на кнопки"""
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        username = user.username or f"user_{user.id}"
        
        try:
            # Парсим данные кнопки
            button_data = query.data
            parts = button_data.split('_')
            button_type = parts[0]
            post_number = int(parts[1])
            
            # Отслеживаем клик
            self.click_tracker.track_click(user.id, username, button_type, post_number)
            
            # Формируем ответ в зависимости от типа кнопки
            if button_type == "interesting":
                response = f"🔥 @{username} отметил пост #{post_number} как **интересный**!"
            elif button_type == "premium":
                response = f"💎 @{username} отметил пост #{post_number} как **премиум**!"
            elif button_type == "contact":
                response = f"📞 @{username} хочет связаться по посту #{post_number}!"
            elif button_type == "save":
                response = f"📋 @{username} сохранил пост #{post_number}!"
            elif button_type == "stats":
                response = self.click_tracker.get_click_stats()
            else:
                response = f"👆 @{username} нажал кнопку {button_type} на посте #{post_number}"
                
            await query.edit_message_text(
                text=f"{query.message.text}\n\n➡️ {response}",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=query.message.reply_markup
            )
            
        except Exception as e:
            logger.error(f"❌ Ошибка обработки клика: {e}")
            await query.edit_message_text(
                text=query.message.text + f"\n\n❌ Ошибка обработки клика"
            )
            
    async def stats_command(self, update, context):
        """Команда статистики"""
        if update.effective_user.id != self.config.ADMIN_ID:
            return
            
        stats = self.click_tracker.get_click_stats()
        await update.message.reply_text(stats, parse_mode=ParseMode.MARKDOWN)
        
    def setup_handlers(self, application):
        """Настройка обработчиков"""
        application.add_handler(CommandHandler("start", self.start_command))
        application.add_handler(CommandHandler("copy_vlad", self.copy_vlad_command))
        application.add_handler(CommandHandler("stats", self.stats_command))
        
        application.add_handler(CallbackQueryHandler(self.handle_button_click))
        
    def run(self):
        """Запуск бота"""
        application = Application.builder().token(self.config.BOT_TOKEN).build()
        self.setup_handlers(application)
        
        logger.info("📋 Latest Posts Copier готов к работе!")
        application.run_polling(drop_pending_updates=True)

def main():
    try:
        copier = LatestPostsCopier()
        copier.run()
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
