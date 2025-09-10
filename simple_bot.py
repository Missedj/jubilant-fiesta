#!/usr/bin/env python3
import asyncio
import logging
from datetime import datetime
from telegram.ext import Application, CommandHandler
from config_simple import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleBot:
    def __init__(self):
        self.config = Config()
        self.config.validate()
        
    async def start_command(self, update, context):
        if update.effective_user.id != self.config.ADMIN_ID:
            await update.message.reply_text("❌ Доступ запрещен")
            return
            
        status_text = f"""🤖 ПРОСТОЙ БОТ

📊 СТАТУС:
▫️ Время: {datetime.now().strftime('%H:%M:%S')}
▫️ Admin ID: {self.config.ADMIN_ID}
▫️ Group ID: {self.config.GROUP_ID}

🚀 КОМАНДЫ:
/start - Этот статус
/test - Отправить тестовое сообщение в группу"""
        
        await update.message.reply_text(status_text)
        
    async def test_command(self, update, context):
        if update.effective_user.id != self.config.ADMIN_ID:
            return
            
        try:
            await context.bot.send_message(
                chat_id=self.config.GROUP_ID,
                text=f"🧪 Тестовое сообщение\n⏰ {datetime.now().strftime('%H:%M:%S')}"
            )
            await update.message.reply_text("✅ Тестовое сообщение отправлено!")
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка: {e}")
            
    def run(self):
        app = Application.builder().token(self.config.BOT_TOKEN).build()
        app.add_handler(CommandHandler("start", self.start_command))
        app.add_handler(CommandHandler("test", self.test_command))
        
        logger.info("🚀 Бот запущен!")
        app.run_polling()

if __name__ == '__main__':
    bot = SimpleBot()
    bot.run()
