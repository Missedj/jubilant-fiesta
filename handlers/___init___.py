"""
Пакет обработчиков команд
"""

from .commands import *
from .moderation import *
from .analytics import *

def setup_handlers(application):
    """Настройка всех обработчиков"""
    from .commands import setup_command_handlers
    from .moderation import setup_moderation_handlers
    from .analytics import setup_analytics_handlers
    
    setup_command_handlers(application)
    setup_moderation_handlers(application)
    setup_analytics_handlers(application)