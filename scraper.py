"""
Улучшенный модуль веб-скрапинга с лучшим поиском постов
"""

import aiohttp
import asyncio
import random
import re
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class ImprovedChannelScraper:
    def __init__(self):
        self.session = None
        
        # Расширенный список User-Agent
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0'
        ]
        
        self.min_delay = 2
        self.max_delay = 5
        self.max_retries = 3
        
    async def get_session(self) -> aiohttp.ClientSession:
        """Получение HTTP сессии"""
        if self.session is None or self.session.closed:
            headers = {
                'User-Agent': random.choice(self.user_agents),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'max-age=0',
                'DNT': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none'
            }
            
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=timeout,
                connector=aiohttp.TCPConnector(limit=10)
            )
            
        return self.session
        
    async def scrape_channel(self, channel_username: str, limit: int = 50) -> List[Dict]:
        """Улучшенное сканирование канала"""
        posts = []
        channel_clean = channel_username.replace('@', '')
        
        logger.info(f"🔍 Сканирование канала: {channel_username}")
        
        # Пробуем несколько методов последовательно
        methods = [
            ('web_version', self._scrape_via_web_version),
            ('web_version_mobile', self._scrape_via_mobile_version),
            ('embed_version', self._scrape_via_embed)
        ]
        
        for method_name, method_func in methods:
            try:
                logger.info(f"🔄 Пробуем метод: {method_name}")
                posts = await method_func(channel_clean, limit)
                
                if posts:
                    logger.info(f"✅ Метод {method_name} нашел {len(posts)} постов")
                    break
                else:
                    logger.warning(f"⚠️ Метод {method_name} не дал результатов")
                    
            except Exception as e:
                logger.error(f"❌ Ошибка метода {method_name}: {e}")
                continue
                
        # Пауза между каналами
        delay = random.uniform(self.min_delay, self.max_delay)
        await asyncio.sleep(delay)
        
        logger.info(f"📊 Итого найдено постов для {channel_username}: {len(posts)}")
        return posts
        
    async def _scrape_via_web_version(self, channel: str, limit: int) -> List[Dict]:
        """Основной метод через веб-версию"""
        posts = []
        url = f"https://t.me/s/{channel}"
        
        session = await self.get_session()
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"📡 Запрос к: {url} (попытка {attempt + 1})")
                
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        logger.info(f"📄 Получено HTML: {len(html)} символов")
                        
                        posts = self._parse_web_html_improved(html, channel)
                        logger.info(f"📝 Извлечено постов: {len(posts)}")
                        break
                        
                    elif response.status == 429:
                        wait_time = (attempt + 1) * 10
                        logger.warning(f"⚠️ Rate limit, ждем {wait_time} секунд...")
                        await asyncio.sleep(wait_time)
                    else:
                        logger.warning(f"⚠️ HTTP {response.status} для {url}")
                        
            except Exception as e:
                logger.error(f"❌ Попытка {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    
        return posts[:limit]
        
    async def _scrape_via_mobile_version(self, channel: str, limit: int) -> List[Dict]:
        """Мобильная версия (иногда показывает больше постов)"""
        posts = []
        url = f"https://t.me/s/{channel}"
        
        session = await self.get_session()
        
        # Меняем User-Agent на мобильный
        mobile_headers = {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1'
        }
        
        try:
            async with session.get(url, headers=mobile_headers) as response:
                if response.status == 200:
                    html = await response.text()
                    posts = self._parse_web_html_improved(html, channel)
                    
        except Exception as e:
            logger.error(f"❌ Мобильная версия: {e}")
            
        return posts[:limit]
        
    async def _scrape_via_embed(self, channel: str, limit: int) -> List[Dict]:
        """Embed версия"""
        posts = []
        url = f"https://t.me/{channel}"
        
        session = await self.get_session()
        
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    posts = self._parse_web_html_improved(html, channel)
                    
        except Exception as e:
            logger.error(f"❌ Embed версия: {e}")
            
        return posts[:limit]
        
    def _parse_web_html_improved(self, html: str, channel: str) -> List[Dict]:
        """Улучшенный парсинг HTML с поиском всех возможных постов"""
        posts = []
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Расширенный поиск постов - ищем разные классы и структуры
            message_selectors = [
                'div.tgme_widget_message',
                'div.tgme_widget_message_wrap',
                'div.js-widget_message',
                'div.tgme_widget_message_bubble',
                'article',
                '[data-post]'
            ]
            
            all_messages = []
            
            for selector in message_selectors:
                try:
                    messages = soup.select(selector)
                    if messages:
                        logger.info(f"🎯 Селектор '{selector}' нашел: {len(messages)} элементов")
                        all_messages.extend(messages)
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка селектора '{selector}': {e}")
                    continue
                    
            # Убираем дубли по тексту
            unique_messages = []
            seen_texts = set()
            
            for msg in all_messages:
                text_elem = self._find_text_element(msg)
                if text_elem:
                    text = text_elem.get_text(separator=' ', strip=True)
                    text_key = text[:100] if text else ""  # Первые 100 символов как ключ
                    
                    if text_key and text_key not in seen_texts and len(text) > 30:
                        seen_texts.add(text_key)
                        unique_messages.append(msg)
                        
            logger.info(f"📋 Уникальных сообщений после фильтрации: {len(unique_messages)}")
            
            # Извлекаем данные из каждого поста
            for i, msg in enumerate(unique_messages):
                try:
                    post_data = self._extract_post_data_improved(msg, channel, i + 1)
                    if post_data:
                        posts.append(post_data)
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка извлечения поста {i + 1}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"❌ Ошибка парсинга HTML: {e}")
            
        return posts
        
    def _find_text_element(self, message_element) -> Optional:
        """Поиск текстового элемента в посте"""
        text_selectors = [
            '.tgme_widget_message_text',
            '.js-message_text',
            '.tgme_widget_message_content',
            '.message-text',
            'div[dir="auto"]',
            'p',
            '.text'
        ]
        
        for selector in text_selectors:
            text_elem = message_element.select_one(selector)
            if text_elem and text_elem.get_text(strip=True):
                return text_elem
                
        # Если не нашли по селекторам, ищем любой текст
        text = message_element.get_text(strip=True)
        if text and len(text) > 30:
            return message_element
            
        return None
        
    def _extract_post_data_improved(self, element, channel: str, index: int) -> Optional[Dict]:
        """Улучшенное извлечение данных поста"""
        try:
            # Текст поста
            text_elem = self._find_text_element(element)
            if not text_elem:
                return None
                
            text = text_elem.get_text(separator='\n', strip=True)
            
            # Фильтруем слишком короткие посты
            if len(text) < 30:
                return None
                
            # Фильтруем служебные сообщения
            service_keywords = [
                'присоединился к группе',
                'покинул группе',
                'изменил фото',
                'изменил название',
                'закрепил сообщение'
            ]
            
            if any(keyword in text.lower() for keyword in service_keywords):
                return None
                
            # ID поста (пробуем извлечь из разных мест)
            post_id = self._extract_post_id(element, index)
            
            # Дата поста
            post_date = self._extract_post_date(element)
            
            # Медиа информация
            media_info = self._extract_media_info(element)
            
            # URL поста
            post_url = f"https://t.me/s/{channel}/{post_id}" if post_id else f"https://t.me/s/{channel}"
            
            return {
                'id': post_id,
                'text': text,
                'channel': f"@{channel}",
                'date': post_date,
                'source': 'web_improved',
                'media': media_info,
                'url': post_url,
                'length': len(text),
                'lines': len(text.split('\n'))
            }
            
        except Exception as e:
            logger.warning(f"⚠️ Ошибка извлечения поста: {e}")
            return None
            
    def _extract_post_id(self, element, fallback_index: int) -> int:
        """Извлечение ID поста"""
        # Ищем в ссылках
        links = element.find_all('a', href=True)
        for link in links:
            href = link['href']
            if '/s/' in href and href.split('/')[-1].isdigit():
                return int(href.split('/')[-1])
                
        # Ищем в data-атрибутах
        for attr in ['data-post-id', 'data-message-id', 'data-id']:
            if element.get(attr):
                try:
                    return int(element[attr])
                except:
                    continue
                    
        # Ищем в классах или ID элемента
        element_id = element.get('id', '')
        if element_id:
            numbers = re.findall(r'\d+', element_id)
            if numbers:
                return int(numbers[-1])
                
        # Fallback - используем индекс
        return 1000 + fallback_index
        
    def _extract_post_date(self, element) -> str:
        """Извлечение даты поста"""
        # Ищем элементы времени
        time_elem = element.find('time')
        if time_elem:
            datetime_attr = time_elem.get('datetime')
            if datetime_attr:
                return datetime_attr
                
        # Ищем по классам даты
        date_selectors = [
            '.tgme_widget_message_date',
            '.js-message_date',
            '.message-date',
            '.date'
        ]
        
        for selector in date_selectors:
            date_elem = element.select_one(selector)
            if date_elem:
                title = date_elem.get('title')
                if title:
                    return title
                    
        return datetime.now().isoformat()
        
    def _extract_media_info(self, element) -> Dict:
        """Извлечение информации о медиа"""
        media_info = {}
        
        # Фото
        if element.select('.tgme_widget_message_photo, .js-message_photo, img'):
            media_info['type'] = 'photo'
            
        # Видео
        elif element.select('.tgme_widget_message_video, .js-message_video, video'):
            media_info['type'] = 'video'
            
        # Документы
        elif element.select('.tgme_widget_message_document, .js-message_document'):
            media_info['type'] = 'document'
            
        # Стикеры
        elif element.select('.tgme_widget_message_sticker'):
            media_info['type'] = 'sticker'
            
        return media_info
        
    async def close(self):
        """Закрытие сессии"""
        if self.session and not self.session.closed:
            await self.session.close()
            
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()