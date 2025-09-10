"""
Обработчики основных команд
"""

import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, MessageHandler, filters

logger = logging.getLogger(__name__)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    if update.effective_user.id != context.bot_data['config'].ADMIN_ID:
        await update.message.reply_text("❌ Доступ запрещен")
        return
        
    welcome_text = f"""
🤖 **Smart Web Scraper Bot**

🔍 **Активные каналы:** {len(context.bot_data['config'].MONITORED_CHANNELS)}
📊 **Минимальный порог:** {context.bot_data['config'].MIN_SCORE_THRESHOLD} баллов
⏰ **Интервал сканирования:** {context.bot_data['config'].SCAN_INTERVAL // 60} минут

**Команды:**
/start - Это сообщение
/scan - Ручное сканирование
/stats - Статистика
/pending - Посты на модерации
/settings - Настройки
/help - Справка

**Автоматическое сканирование:** {'✅ Включено' if context.bot_data['config'].ENABLE_AUTO_SCAN else '❌ Отключено'}
    """
    
    keyboard = [
        [
            InlineKeyboardButton("🔍 Сканировать", callback_data="cmd_scan"),
            InlineKeyboardButton("📊 Статистика", callback_data="cmd_stats")
        ],
        [
            InlineKeyboardButton("📋 На модерации", callback_data="cmd_pending"),
            InlineKeyboardButton("⚙️ Настройки", callback_data="cmd_settings")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')

async def scan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /scan - ручное сканирование"""
    if update.effective_user.id != context.bot_data['config'].ADMIN_ID:
        return
        
    status_message = await update.message.reply_text("🔍 Запуск ручного сканирования каналов...")
    
    try:
        bot_instance = context.bot_data['bot_instance']
        await bot_instance.scan_channels_job(context)
        
        await status_message.edit_text("✅ Ручное сканирование завершено! Проверьте новые посты.")
        
    except Exception as e:
        logger.error(f"❌ Ошибка ручного сканирования: {e}")
        await status_message.edit_text(f"❌ Ошибка сканирования: {str(e)}")

async def add_post_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /add - ручное добавление поста"""
    if update.effective_user.id != context.bot_data['config'].ADMIN_ID:
        return
        
    context.user_data['waiting_for_manual_post'] = True
    
    await update.message.reply_text("""
✏️ **Ручное добавление поста**

Отправьте текст поста, который хотите добавить в очередь модерации.

Бот автоматически проанализирует и оценит пост.

Для отмены используйте /cancel
    """, parse_mode='Markdown')

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /cancel - отмена текущей операции"""
    if update.effective_user.id != context.bot_data['config'].ADMIN_ID:
        return
        
    # Очищаем все состояния пользователя
    context.user_data.clear()
    
    await update.message.reply_text("✅ Операция отменена")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help - справка"""
    if update.effective_user.id != context.bot_data['config'].ADMIN_ID:
        return
        
    help_text = """
📚 **СПРАВКА ПО БОТУ**

🔍 **Сканирование:**
• Бот автоматически сканирует каналы каждые 30 минут
• Использует безопасный веб-скрапинг (никаких User API)
• Анализирует посты и отправляет лучшие на модерацию

📊 **Система оценки:**
• Автомобильные бренды (×3 балла)
• Ценовые индикаторы (×2 балла)
• Призывы к действию (×2 балла)
• Технические характеристики (×1 балл)
• Показатели качества (×1 балл)

🎛️ **Модерация:**
• Одобрить - публикует пост с CTA кнопками
• Отклонить - удаляет из очереди
• Редактировать - позволяет изменить текст
• Полный текст - показывает весь пост

⚙️ **Настройки:**
• Минимальный порог: {min_score} баллов
• Интервал сканирования: {interval} минут
• Мониторинг: {channels} каналов

🛡️ **Безопасность:**
• Только веб-скрапинг публичных страниц
• Никаких User API или аккаунтов
• Защита от блокировок IP
• Ротация User-Agent

💡 **Советы:**
• Проверяйте статистику для улучшения настроек
• Редактируйте посты для увеличения конверсии
• Добавляйте эмоциональные триггеры
• Используйте призывы к действию
    """.format(
        min_score=context.bot_data['config'].MIN_SCORE_THRESHOLD,
        interval=context.bot_data['config'].SCAN_INTERVAL // 60,
        channels=len(context.bot_data['config'].MONITORED_CHANNELS)
    )
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def handle_manual_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ручного добавления поста"""
    if not context.user_data.get('waiting_for_manual_post'):
        return
        
    if update.effective_user.id != context.bot_data['config'].ADMIN_ID:
        return
        
    text = update.message.text
    if not text or len(text.strip()) < 20:
        await update.message.reply_text("❌ Пост слишком короткий (минимум 20 символов)")
        return
        
    try:
        # Анализируем пост
        analyzer = context.bot_data['analyzer']
        database = context.bot_data['database']
        
        score, keywords, analysis = analyzer.analyze_post(text)
        
        if score >= 3:  # Более низкий порог для ручного добавления
            # Сохраняем в БД
            post_id = database.save_post_for_moderation(
                channel='manual',
                message_id=0,
                text=text,
                score=score,
                keywords=keywords,
                analysis=analysis
            )
            
            # Отправляем на модерацию
            from .moderation import send_moderation_message
            await send_moderation_message(
                context, post_id, 
                {'text': text, 'channel': 'manual', 'id': 0}, 
                score, keywords, analysis
            )
            
            await update.message.reply_text(f"✅ Пост добавлен в очередь модерации!\n📊 Оценка: {score} баллов")
            
        else:
            await update.message.reply_text(f"❌ Пост не прошел минимальный порог (оценка: {score}, нужно минимум 3)")
            
    except Exception as e:
        logger.error(f"❌ Ошибка обработки ручного поста: {e}")
        await update.message.reply_text(f"❌ Ошибка обработки: {str(e)}")
        
    # Сбрасываем состояние
    context.user_data['waiting_for_manual_post'] = False

def setup_command_handlers(application):
    """Настройка обработчиков команд"""
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("scan", scan_command))
    application.add_handler(CommandHandler("add", add_post_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    application.add_handler(CommandHandler("help", help_command))
    
    # Обработка текстовых сообщений
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, 
        handle_manual_post
    ))