#!/usr/bin/env python3
"""
SMART BUSINESS BOT - Поиск коммерчески интересных авто + вирусного контента
Для компании по импорту автомобилей из Азии
"""

import asyncio
import logging
import os
import sys
from datetime import datetime

try:
    from bs4 import BeautifulSoup
    import aiohttp
except ImportError as e:
    print(f"❌ Недостает зависимостей: {e}")
    sys.exit(1)

try:
    from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
except ImportError as e:
    print(f"❌ Ошибка импорта Telegram: {e}")
    sys.exit(1)

from config_simple import Config
from smart_content_analyzer import SmartContentAnalyzer

# Логирование
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/smart_business_bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class BusinessScraper:
    def __init__(self):
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
    async def get_business_content(self, channel_username, target_count=200):
        """Поиск коммерчески интересного контента"""
        posts = []
        channel_clean = channel_username.replace('@', '')
        
        logger.info(f"💼 БИЗНЕС ПОИСК: {channel_username}")
        
        try:
            import random
            headers = {
                'User-Agent': random.choice(self.user_agents),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
            }
            
            timeout = aiohttp.ClientTimeout(total=45)
            
            async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
                # Множественные попытки получения контента
                for page in range(15):  # До 15 страниц
                    if len(posts) >= target_count:
                        break
                        
                    url = f"https://t.me/s/{channel_clean}"
                    if page > 0 and posts:
                        # Пагинация
                        min_id = min(post.get('id', 999999) for post in posts)
                        url = f"{url}?before={min_id}"
                        
                    logger.info(f"📄 Страница {page + 1}: {url}")
                    
                    try:
                        async with session.get(url) as response:
                            if response.status == 200:
                                html = await response.text()
                                page_posts = self._extract_business_posts(html, channel_clean)
                                
                                if page_posts:
                                    posts.extend(page_posts)
                                    logger.info(f"💼 Страница {page + 1}: +{len(page_posts)} постов (всего: {len(posts)})")
                                else:
                                    logger.info(f"📄 Страница {page + 1}: новых постов нет")
                                    if page > 3:  # Если после 3 страниц ничего нет - стоп
                                        break
                                        
                    except Exception as e:
                        logger.warning(f"⚠️ Ошибка страницы {page + 1}: {e}")
                        continue
                        
                    await asyncio.sleep(random.uniform(2, 4))
                    
        except Exception as e:
            logger.error(f"❌ Ошибка бизнес поиска: {e}")
            
        unique_posts = self._remove_duplicates(posts)
        logger.info(f"💼 Итого уникальных постов: {len(unique_posts)}")
        
        return unique_posts[:target_count]
        
    def _extract_business_posts(self, html, channel):
        """Извлечение постов с бизнес фокусом"""
        posts = []
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Все возможные селекторы постов
            selectors = [
                'div.tgme_widget_message',
                'div.tgme_widget_message_wrap',
                'div.js-widget_message',
                'article.tgme_widget_message'
            ]
            
            found_elements = []
            for selector in selectors:
                elements = soup.select(selector)
                if elements:
                    found_elements.extend(elements)
                    
            # Если стандартные не сработали
            if not found_elements:
                all_divs = soup.find_all('div')
                for div in all_divs:
                    text = div.get_text(strip=True)
                    if len(text) > 50 and self._has_business_indicators(text):
                        found_elements.append(div)
                        
            logger.info(f"🔍 Найдено элементов: {len(found_elements)}")
            
            # Обрабатываем элементы
            seen_texts = set()
            for element in found_elements:
                try:
                    post_data = self._extract_post_data(element, channel)
                    if post_data:
                        text_key = post_data['text'][:50].strip().lower()
                        if text_key and len(text_key) > 20 and text_key not in seen_texts:
                            seen_texts.add(text_key)
                            posts.append(post_data)
                            
                except Exception as e:
                    continue
                    
        except Exception as e:
            logger.error(f"❌ Ошибка извлечения: {e}")
            
        return posts
        
    def _has_business_indicators(self, text):
        """Проверка на бизнес индикаторы"""
        text_lower = text.lower()
        
        # Автомобильные бренды
        car_brands = [
            'toyota', 'honda', 'nissan', 'mazda', 'subaru', 'mitsubishi',
            'hyundai', 'kia', 'genesis', 'lexus', 'infiniti', 'acura',
            'haval', 'geely', 'chery', 'byd', 'hongqi', 'lynk', 'tank', 'nio'
        ]
        
        # Ключевые слова
        keywords = [
            'автомобиль', 'машина', 'авто', 'новинка', 'модель',
            'премиум', 'люкс', 'технология', 'электро', 'гибрид'
        ]
        
        has_brand = any(brand in text_lower for brand in car_brands)
        has_keyword = any(keyword in text_lower for keyword in keywords)
        
        return has_brand or has_keyword
        
    def _extract_post_data(self, element, channel):
        """Извлечение данных поста"""
        try:
            # Текст поста
            text_selectors = [
                '.tgme_widget_message_text',
                '.js-message_text',
                'div[dir="auto"]'
            ]
            
            text = ""
            for selector in text_selectors:
                text_elem = element.select_one(selector)
                if text_elem:
                    text = text_elem.get_text(separator='\n', strip=True)
                    break
                    
            if not text:
                text = element.get_text(separator='\n', strip=True)
                
            text = self._clean_text(text)
            
            if len(text) < 30:
                return None
                
            # ID поста
            post_id = None
            for link in element.find_all('a', href=True):
                href = link['href']
                if href and href.split('/')[-1].isdigit():
                    post_id = int(href.split('/')[-1])
                    break
                    
            if not post_id:
                import hashlib
                post_id = int(hashlib.md5(text[:50].encode()).hexdigest()[:8], 16) % 10000
                
            return {
                'id': post_id,
                'text': text,
                'channel': f"@{channel}",
                'length': len(text),
                'url': f"https://t.me/s/{channel}/{post_id}",
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return None
            
    def _clean_text(self, text):
        """Очистка текста"""
        if not text:
            return ""
            
        import re
        
        # Удаляем служебные фразы
        patterns = [
            'View in Telegram', 'Просмотреть в Telegram',
            'Subscribe to', 'Forward from'
        ]
        
        for pattern in patterns:
            text = text.replace(pattern, '')
            
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
        
    def _remove_duplicates(self, posts):
        """Удаление дубликатов"""
        seen_texts = set()
        unique_posts = []
        
        for post in posts:
            text_key = post['text'][:100].strip().lower()
            if text_key not in seen_texts:
                seen_texts.add(text_key)
                unique_posts.append(post)
                
        return unique_posts

class SmartBusinessBot:
    def __init__(self):
        self.config = Config()
        self.config.validate()
        
        self.scraper = BusinessScraper()
        self.analyzer = SmartContentAnalyzer()
        
        self.posts_storage = {}
        self.post_counter = 1
        
        logger.info("💼 Smart Business Bot запущен")
        
    async def start_command(self, update, context):
        if update.effective_user.id != self.config.ADMIN_ID:
            await update.message.reply_text("❌ Доступ запрещен")
            return
            
        welcome_text = f"""💼 SMART BUSINESS BOT

🎯 СПЕЦИАЛИЗАЦИЯ:
• Коммерчески интересные автомобили
• Вирусный контент для соцсетей
• Бизнес аналитика постов

⚡ ВОЗМОЖНОСТИ:
• Анализ трендов и новинок
• Поиск премиум брендов
• Детекция вирусного контента
• Оценка коммерческого потенциала

📊 СТАТУС:
Время: {datetime.now().strftime('%H:%M:%S')}
Постов в памяти: {len(self.posts_storage)}

🚀 КОМАНДЫ:
/start - Статус системы
/business_scan - Бизнес сканирование
/vlad_business - Анализ Vlad Truck (200 постов)
/analyze - Анализ произвольного текста
/top_business - Лучшие бизнес находки
/top_viral - Лучший вирусный контент
/stats - Детальная аналитика"""
        
        await update.message.reply_text(welcome_text)
        
    async def vlad_business_command(self, update, context):
        """Бизнес анализ Vlad Truck"""
        if update.effective_user.id != self.config.ADMIN_ID:
            return
            
        status_msg = await update.message.reply_text("💼 БИЗНЕС АНАЛИЗ @vlad_truck\nЦель: 200 постов + умный анализ")
        
        try:
            start_time = datetime.now()
            
            # Получаем посты
            posts = await self.scraper.get_business_content('@vlad_truck', target_count=200)
            
            if posts:
                await status_msg.edit_text(f"🧠 Анализируем {len(posts)} постов с бизнес логикой...")
                
                # Умный анализ каждого поста
                business_winners = []
                viral_winners = []
                total_analyzed = 0
                
                for i, post in enumerate(posts):
                    analysis = self.analyzer.analyze_content(post['text'])
                    total_analyzed += 1
                    
                    post_data = {
                        'post': post,
                        'analysis': analysis
                    }
                    
                    # Сохраняем если интересно для бизнеса или вирусности
                    if analysis.commercial_score >= 12 or analysis.viral_score >= 10:
                        self.posts_storage[self.post_counter] = post_data
                        
                        if analysis.commercial_score >= 12:
                            business_winners.append(self.post_counter)
                        if analysis.viral_score >= 10:
                            viral_winners.append(self.post_counter)
                            
                        self.post_counter += 1
                        
                    # Прогресс каждые 50 постов
                    if (i + 1) % 50 == 0:
                        await status_msg.edit_text(f"🧠 Проанализировано {i + 1}/{len(posts)} постов...")
                        
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                
                # Отчет
                report = f"""💼 БИЗНЕС АНАЛИЗ ЗАВЕРШЕН

📊 @vlad_truck РЕЗУЛЬТАТЫ:
▫️ Всего постов найдено: {len(posts)}
▫️ Проанализировано: {total_analyzed}
▫️ Коммерчески интересных: {len(business_winners)}
▫️ Вирусно привлекательных: {len(viral_winners)}
▫️ Сохранено в базу: {len([p for p in self.posts_storage.values() if p['post']['channel'] == '@vlad_truck'])}

⏱️ Время: {duration:.1f} сек
🎯 Цель 200 постов: {'✅ ДОСТИГНУТА' if len(posts) >= 200 else f'❌ Получено {len(posts)}'}

🏆 ТОП НАХОДКИ:"""
                
                # Топ бизнес находки
                if business_winners:
                    top_business = sorted(
                        [(pid, self.posts_storage[pid]) for pid in business_winners[-3:]],
                        key=lambda x: x[1]['analysis'].commercial_score,
                        reverse=True
                    )
                    
                    report += "\n\n💼 ТОП БИЗНЕС:"
                    for pid, data in top_business:
                        analysis = data['analysis']
                        report += f"\n#{pid}: {analysis.commercial_score} баллов"
                        report += f"\n   {analysis.business_potential}"
                        report += f"\n   {analysis.target_audience}"
                        
                # Топ вирусные
                if viral_winners:
                    top_viral = sorted(
                        [(pid, self.posts_storage[pid]) for pid in viral_winners[-3:]],
                        key=lambda x: x[1]['analysis'].viral_score,
                        reverse=True
                    )
                    
                    report += "\n\n🚀 ТОП ВИРУСНЫЕ:"
                    for pid, data in top_viral:
                        analysis = data['analysis']
                        report += f"\n#{pid}: {analysis.viral_score} баллов"
                        report += f"\n   {analysis.viral_potential}"
                        report += f"\n   {analysis.content_type}"
                        
                # Кнопки
                keyboard = []
                if business_winners:
                    row = []
                    for pid in business_winners[-3:]:
                        row.append(InlineKeyboardButton(f"💼 #{pid}", callback_data=f"biz_{pid}"))
                        if len(row) == 3:
                            keyboard.append(row)
                            row = []
                    if row:
                        keyboard.append(row)
                        
                if viral_winners:
                    row = []
                    for pid in viral_winners[-3:]:
                        row.append(InlineKeyboardButton(f"🚀 #{pid}", callback_data=f"viral_{pid}"))
                        if len(row) == 3:
                            keyboard.append(row)
                            row = []
                    if row:
                        keyboard.append(row)
                        
                reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
                await status_msg.edit_text(report, reply_markup=reply_markup)
                
            else:
                await status_msg.edit_text("❌ БИЗНЕС АНАЛИЗ НЕ УДАЛСЯ\nПосты не найдены")
                
        except Exception as e:
            logger.error(f"❌ Ошибка бизнес анализа: {e}")
            await status_msg.edit_text(f"❌ ОШИБКА: {str(e)}")
            
    async def analyze_command(self, update, context):
        if update.effective_user.id != self.config.ADMIN_ID:
            return
            
        context.user_data['waiting_for_analysis'] = True
        await update.message.reply_text("🧠 Отправьте текст для умного бизнес анализа")
        
    async def handle_text_analysis(self, update, context):
        if not context.user_data.get('waiting_for_analysis'):
            return
            
        if update.effective_user.id != self.config.ADMIN_ID:
            return
            
        text = update.message.text
        context.user_data['waiting_for_analysis'] = False
        
        try:
            analysis = self.analyzer.analyze_content(text)
            
            result = f"""🧠 УМНЫЙ АНАЛИЗ ЗАВЕРШЕН

📊 ОБЩИЕ ПОКАЗАТЕЛИ:
▫️ Общий счет: {analysis.total_score} баллов
▫️ Коммерческий: {analysis.commercial_score} баллов  
▫️ Вирусный: {analysis.viral_score} баллов

💼 БИЗНЕС ПОТЕНЦИАЛ:
{analysis.business_potential}
▫️ Целевая аудитория: {analysis.target_audience}
▫️ Маржинальность: {analysis.target_margin}
▫️ Скорость продаж: {analysis.sales_speed}

🚀 ВИРУСНЫЙ ПОТЕНЦИАЛ:
{analysis.viral_potential}
▫️ Тип контента: {analysis.content_type}
▫️ Вовлеченность: {analysis.engagement_level}
▫️ Вероятность репостов: {analysis.sharing_probability}

🎯 ПЛАН ДЕЙСТВИЙ:
{analysis.action_plan}

💡 РЕКОМЕНДАЦИЯ:
{analysis.recommendation}"""

            if analysis.car_highlights:
                result += f"\n\n🚗 АВТО ПЛЮСЫ:\n" + "\n".join([f"▫️ {h}" for h in analysis.car_highlights[:3]])
                
            if analysis.content_highlights:
                result += f"\n\n📱 КОНТЕНТ ПЛЮСЫ:\n" + "\n".join([f"▫️ {h}" for h in analysis.content_highlights[:3]])
                
            await update.message.reply_text(result)
            
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка анализа: {str(e)}")
            
    async def handle_callback(self, update, context):
        query = update.callback_query
        await query.answer()
        
        if query.from_user.id != self.config.ADMIN_ID:
            return
            
        data = query.data
        
        try:
            if data.startswith('biz_'):
                post_id = int(data.split('_')[-1])
                await self._show_business_post(query, post_id)
            elif data.startswith('viral_'):
                post_id = int(data.split('_')[-1])
                await self._show_viral_post(query, post_id)
                
        except Exception as e:
            logger.error(f"❌ Ошибка callback: {e}")
            await query.edit_message_text(f"❌ Ошибка: {str(e)[:100]}")
            
    async def _show_business_post(self, query, post_id):
        if post_id not in self.posts_storage:
            await query.edit_message_text("❌ Пост не найден")
            return
            
        data = self.posts_storage[post_id]
        post = data['post']
        analysis = data['analysis']
        
        detail = f"""💼 БИЗНЕС ПОСТ #{post_id}

📊 КОММЕРЧЕСКИЙ АНАЛИЗ:
▫️ Бизнес счет: {analysis.commercial_score} баллов
▫️ {analysis.business_potential}
▫️ Целевая аудитория: {analysis.target_audience}
▫️ Маржинальность: {analysis.target_margin}
▫️ Скорость продаж: {analysis.sales_speed}

🎯 ПЛАН ДЕЙСТВИЙ:
{analysis.action_plan}

📝 ТЕКСТ ПОСТА:
{post['text'][:400]}{'...' if len(post['text']) > 400 else ''}

🔗 Источник: {post['channel']}"""
        
        await query.edit_message_text(detail)
        
    async def _show_viral_post(self, query, post_id):
        if post_id not in self.posts_storage:
            await query.edit_message_text("❌ Пост не найден")
            return
            
        data = self.posts_storage[post_id]
        post = data['post']
        analysis = data['analysis']
        
        detail = f"""🚀 ВИРУСНЫЙ ПОСТ #{post_id}

📈 ВИРУСНЫЙ АНАЛИЗ:
▫️ Вирусный счет: {analysis.viral_score} баллов
▫️ {analysis.viral_potential}
▫️ Тип контента: {analysis.content_type}
▫️ Вовлеченность: {analysis.engagement_level}
▫️ Репосты: {analysis.sharing_probability}

📱 ИСПОЛЬЗОВАНИЕ:
Отлично подойдет для соцсетей и продвижения

📝 ТЕКСТ ПОСТА:
{post['text'][:400]}{'...' if len(post['text']) > 400 else ''}

🔗 Источник: {post['channel']}"""
        
        await query.edit_message_text(detail)
        
    def setup_handlers(self, application):
        application.add_handler(CommandHandler("start", self.start_command))
        application.add_handler(CommandHandler("vlad_business", self.vlad_business_command))
        application.add_handler(CommandHandler("analyze", self.analyze_command))
        
        application.add_handler(CallbackQueryHandler(self.handle_callback))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text_analysis))
        
    def run(self):
        application = Application.builder().token(self.config.BOT_TOKEN).build()
        self.setup_handlers(application)
        
        logger.info("💼 Smart Business Bot готов к работе!")
        application.run_polling(drop_pending_updates=True)

def main():
    try:
        bot = SmartBusinessBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
