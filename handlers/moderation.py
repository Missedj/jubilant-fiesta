"""
Обработчики модерации постов
"""

import json
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler

logger = logging.getLogger(__name__)

async def send_moderation_message(context: ContextTypes.DEFAULT_TYPE, post_id: int, 
                                post: dict, score: int, keywords: dict, analysis):
    """Отправка поста админу на модерацию"""
    
    # Формируем информацию о ключевых словах
    keywords_text = ""
    if keywords:
        for category, words in keywords.items():
            if words:
                category_name = {
                    'car_brands': '🚗 Автобренды',