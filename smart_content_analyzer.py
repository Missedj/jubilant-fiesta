"""
SMART CONTENT ANALYZER - Комплексный анализатор для автоимпорта
1. Коммерчески интересные автомобили для бизнеса
2. Вирусный/интересный контент для соцсетей
"""

import re
import logging
from typing import Dict, List, Tuple
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class SmartAnalysis:
    total_score: int
    commercial_score: int
    viral_score: int
    
    # Коммерческая привлекательность
    business_potential: str
    target_margin: str
    sales_speed: str
    target_audience: str
    
    # Контент привлекательность  
    viral_potential: str
    engagement_level: str
    content_type: str
    sharing_probability: str
    
    # Общее
    car_highlights: List[str]
    content_highlights: List[str]
    action_plan: str
    recommendation: str

class SmartContentAnalyzer:
    def __init__(self):
        # КОММЕРЧЕСКИЕ АВТО - высокая прибыль
        self.commercial_cars = {
            'premium_japanese': {
                'brands': ['lexus', 'infiniti', 'acura'],
                'weight': 15,
                'margin': 'Высокая',
                'speed': 'Средняя',
                'audience': 'Состоятельные клиенты'
            },
            'popular_japanese': {
                'brands': ['toyota', 'honda', 'mazda', 'subaru'],
                'weight': 12,
                'margin': 'Хорошая', 
                'speed': 'Быстрая',
                'audience': 'Массовый рынок'
            },
            'korean_premium': {
                'brands': ['genesis'],
                'weight': 14,
                'margin': 'Высокая',
                'speed': 'Средняя',
                'audience': 'Премиум сегмент'
            },
            'korean_popular': {
                'brands': ['hyundai', 'kia'],
                'weight': 10,
                'margin': 'Средняя',
                'speed': 'Быстрая',
                'audience': 'Молодые семьи'
            },
            'chinese_premium': {
                'brands': ['byd', 'hongqi', 'zeekr', 'nio', 'xpeng'],
                'weight': 11,
                'margin': 'Хорошая',
                'speed': 'Средняя',
                'audience': 'Тех энтузиасты'
            },
            'chinese_mass': {
                'brands': ['haval', 'geely', 'chery', 'lynk', 'tank'],
                'weight': 8,
                'margin': 'Средняя',
                'speed': 'Быстрая',
                'audience': 'Бюджетный сегмент'
            }
        }
        
        # ТРЕНДЫ И НОВИНКИ - коммерческий интерес
        self.market_trends = {
            'electric_cars': {
                'patterns': [r'электр', r'hybrid', r'гибрид', r'ev\b', r'plug-in'],
                'weight': 12,
                'trend': 'Электрификация',
                'commercial': 'Растущий спрос'
            },
            'suv_crossover': {
                'patterns': [r'suv', r'кроссовер', r'внедорожник', r'паркетник'],
                'weight': 10,
                'trend': 'SUV бум',
                'commercial': 'Стабильный спрос'
            },
            'new_generation': {
                'patterns': [r'новое поколение', r'2024', r'2025', r'обновленный', r'рестайлинг'],
                'weight': 9,
                'trend': 'Новые модели',
                'commercial': 'Ранний спрос'
            },
            'limited_edition': {
                'patterns': [r'лимитированная', r'специальная серия', r'ограниченный тираж'],
                'weight': 13,
                'trend': 'Эксклюзив',
                'commercial': 'Высокая маржа'
            }
        }
        
        # ВИРУСНЫЙ КОНТЕНТ - соцсети
        self.viral_content = {
            'extreme_cars': {
                'patterns': [
                    r'(?:безумн|сумасшедш|невероятн|экстремальн)',
                    r'(?:супер|мега|гипер).*(?:мощн|быстр)',
                    r'(?:рекорд|мировой|первый в мире)'
                ],
                'weight': 12,
                'type': 'Экстремальный контент',
                'engagement': 'Очень высокий'
            },
            'lifestyle_luxury': {
                'patterns': [
                    r'(?:роскош|люкс|премиум|элитн)',
                    r'(?:миллионер|богат|статус|престиж)',
                    r'(?:дорогущ|золот|бриллиант)'
                ],
                'weight': 10,
                'type': 'Лайфстайл',
                'engagement': 'Высокий'
            },
            'comparison_test': {
                'patterns': [
                    r'(?:против|vs|сравнение|тест)',
                    r'(?:что лучше|кто победит)',
                    r'(?:битва|дуэль|противостояние)'
                ],
                'weight': 11,
                'type': 'Сравнительный',
                'engagement': 'Высокий'
            },
            'tech_innovation': {
                'patterns': [
                    r'(?:новая технология|инновация|прорыв)',
                    r'(?:автопилот|умн|искусственный интеллект)',
                    r'(?:будущее|революция|фантастика)'
                ],
                'weight': 9,
                'type': 'Технологии',
                'engagement': 'Средний+'
            },
            'emotional_story': {
                'patterns': [
                    r'(?:история|судьба|мечта)',
                    r'(?:впечатл|поразил|удивил)',
                    r'(?:слезы|эмоции|чувства)'
                ],
                'weight': 8,
                'type': 'Эмоциональный',
                'engagement': 'Средний+'
            }
        }
        
        # ВИЗУАЛЬНАЯ ПРИВЛЕКАТЕЛЬНОСТЬ
        self.visual_appeal = {
            'photo_video': {
                'patterns': [r'фото', r'видео', r'смотрите', r'посмотрите'],
                'weight': 5,
                'appeal': 'Визуальный контент'
            },
            'colors_design': {
                'patterns': [r'цвет', r'дизайн', r'красив', r'стильн', r'элегантн'],
                'weight': 4,
                'appeal': 'Дизайнерский'
            },
            'action_shots': {
                'patterns': [r'в движении', r'на трассе', r'гонки', r'скорость'],
                'weight': 6,
                'appeal': 'Динамичный'
            }
        }
        
        # ЦЕНА И ВЫГОДА
        self.price_factors = {
            'price_mentioned': {
                'patterns': [
                    r'\d+[\s,]*(?:млн|миллион)',
                    r'\$\s*\d+[\s,]*(?:000|k)',
                    r'\d+[\s,]*(?:₩|вон)',
                    r'цена.*\d+'
                ],
                'weight': 8,
                'factor': 'Цена указана'
            },
            'value_proposition': {
                'patterns': [r'выгодно', r'дешевле', r'экономия', r'соотношение'],
                'weight': 6,
                'factor': 'Выгодное предложение'
            },
            'financing': {
                'patterns': [r'кредит', r'рассрочка', r'лизинг', r'финансирование'],
                'weight': 5,
                'factor': 'Финансирование доступно'
            }
        }
        
    def analyze_content(self, text: str) -> SmartAnalysis:
        """Комплексный анализ контента"""
        if not text or len(text) < 20:
            return self._create_empty_analysis("Недостаточно текста")
            
        text_lower = text.lower()
        
        # КОММЕРЧЕСКИЙ АНАЛИЗ
        commercial_score, car_data = self._analyze_commercial_potential(text_lower)
        
        # ВИРУСНЫЙ АНАЛИЗ
        viral_score, content_data = self._analyze_viral_potential(text_lower, text)
        
        # ОБЩИЙ СЧЕТ
        total_score = commercial_score + viral_score
        
        # ДОПОЛНИТЕЛЬНЫЕ ФАКТОРЫ
        visual_bonus = self._calculate_visual_bonus(text_lower)
        price_bonus = self._calculate_price_bonus(text_lower)
        length_bonus = self._calculate_length_bonus(text)
        
        total_score += visual_bonus + price_bonus + length_bonus
        
        return SmartAnalysis(
            total_score=total_score,
            commercial_score=commercial_score,
            viral_score=viral_score,
            
            business_potential=self._assess_business_potential(commercial_score),
            target_margin=car_data.get('margin', 'Неопределена'),
            sales_speed=car_data.get('speed', 'Неопределена'),
            target_audience=car_data.get('audience', 'Неопределена'),
            
            viral_potential=self._assess_viral_potential(viral_score),
            engagement_level=content_data.get('engagement', 'Низкий'),
            content_type=content_data.get('type', 'Обычный'),
            sharing_probability=self._assess_sharing_probability(viral_score),
            
            car_highlights=car_data.get('highlights', []),
            content_highlights=content_data.get('highlights', []),
            action_plan=self._generate_action_plan(commercial_score, viral_score),
            recommendation=self._generate_recommendation(total_score, commercial_score, viral_score)
        )
        
    def _analyze_commercial_potential(self, text_lower: str) -> Tuple[int, Dict]:
        """Анализ коммерческого потенциала автомобилей"""
        score = 0
        data = {'highlights': [], 'margin': 'Неопределена', 'speed': 'Неопределена', 'audience': 'Неопределена'}
        
        # Проверяем бренды
        for category, config in self.commercial_cars.items():
            for brand in config['brands']:
                if brand in text_lower:
                    score += config['weight']
                    data['margin'] = config['margin']
                    data['speed'] = config['speed']
                    data['audience'] = config['audience']
                    data['highlights'].append(f"Бренд: {brand.title()} ({config['margin']} маржа)")
                    break
            if score > 0:
                break
                
        # Проверяем тренды
        for trend, config in self.market_trends.items():
            for pattern in config['patterns']:
                if re.search(pattern, text_lower):
                    score += config['weight']
                    data['highlights'].append(f"Тренд: {config['trend']}")
                    break
                    
        return score, data
        
    def _analyze_viral_potential(self, text_lower: str, original_text: str) -> Tuple[int, Dict]:
        """Анализ вирусного потенциала контента"""
        score = 0
        data = {'highlights': [], 'engagement': 'Низкий', 'type': 'Обычный'}
        
        # Проверяем вирусные паттерны
        for category, config in self.viral_content.items():
            for pattern in config['patterns']:
                if re.search(pattern, text_lower):
                    score += config['weight']
                    data['engagement'] = config['engagement']
                    data['type'] = config['type']
                    data['highlights'].append(f"Контент: {config['type']}")
                    break
                    
        # Бонус за эмодзи
        emoji_count = len(re.findall(r'[🚗🔥⭐💎🏎️🚙🚘⚡🌟💯🎯🔝]', original_text))
        if emoji_count > 0:
            score += min(emoji_count * 2, 8)
            data['highlights'].append(f"Эмодзи: {emoji_count} штук")
            
        # Бонус за CAPS
        caps_ratio = len(re.findall(r'[A-ZА-Я]{3,}', original_text)) / max(len(original_text.split()), 1)
        if caps_ratio > 0.1:
            score += 4
            data['highlights'].append("Эмоциональность: CAPS")
            
        return score, data
        
    def _calculate_visual_bonus(self, text_lower: str) -> int:
        """Бонус за визуальную привлекательность"""
        bonus = 0
        for category, config in self.visual_appeal.items():
            for pattern in config['patterns']:
                if re.search(pattern, text_lower):
                    bonus += config['weight']
                    break
        return bonus
        
    def _calculate_price_bonus(self, text_lower: str) -> int:
        """Бонус за ценовые факторы"""
        bonus = 0
        for category, config in self.price_factors.items():
            for pattern in config['patterns']:
                if re.search(pattern, text_lower):
                    bonus += config['weight']
                    break
        return bonus
        
    def _calculate_length_bonus(self, text: str) -> int:
        """Бонус за длину и структуру"""
        bonus = 0
        if len(text) > 200:
            bonus += 3
        if len(text) > 500:
            bonus += 2
        if text.count('\n') >= 3:
            bonus += 2
        return bonus
        
    def _assess_business_potential(self, score: int) -> str:
        """Оценка бизнес потенциала"""
        if score >= 25:
            return "🔥 Очень высокий - немедленно рассмотреть"
        elif score >= 18:
            return "⭐ Высокий - добавить в планы"
        elif score >= 12:
            return "✅ Средний - рассмотреть при возможности"
        elif score >= 6:
            return "📋 Низкий - для справки"
        else:
            return "❌ Нет коммерческого интереса"
            
    def _assess_viral_potential(self, score: int) -> str:
        """Оценка вирусного потенциала"""
        if score >= 20:
            return "🚀 Вирусный - точно зайдет в соцсетях"
        elif score >= 15:
            return "🔥 Горячий - высокая вовлеченность"
        elif score >= 10:
            return "📈 Хороший - стоит опубликовать"
        elif score >= 5:
            return "😐 Средний - обычный контент"
        else:
            return "💤 Скучный - низкая вовлеченность"
            
    def _assess_sharing_probability(self, score: int) -> str:
        """Вероятность репостов"""
        if score >= 18:
            return "Очень высокая"
        elif score >= 12:
            return "Высокая"
        elif score >= 8:
            return "Средняя"
        else:
            return "Низкая"
            
    def _generate_action_plan(self, commercial_score: int, viral_score: int) -> str:
        """План действий"""
        if commercial_score >= 15 and viral_score >= 12:
            return "🎯 ПРИОРИТЕТ: Коммерческий интерес + Контент для соцсетей"
        elif commercial_score >= 15:
            return "💼 Рассмотреть для бизнеса, изучить поставщиков"
        elif viral_score >= 12:
            return "📱 Отличный контент для соцсетей и продвижения"
        elif commercial_score >= 8:
            return "📋 Добавить в базу потенциальных предложений"
        elif viral_score >= 8:
            return "📸 Можно использовать в контент-плане"
        else:
            return "⏭️ Пропустить, низкий интерес"
            
    def _generate_recommendation(self, total_score: int, commercial_score: int, viral_score: int) -> str:
        """Общая рекомендация"""
        if total_score >= 35:
            return f"🏆 ТОП КОНТЕНТ! Коммерция: {commercial_score}, Вирус: {viral_score} - использовать максимально"
        elif total_score >= 25:
            return f"⭐ Отличный материал! Коммерция: {commercial_score}, Вирус: {viral_score} - высокий приоритет"
        elif total_score >= 18:
            return f"✅ Хороший контент. Коммерция: {commercial_score}, Вирус: {viral_score} - рассмотреть"
        elif total_score >= 12:
            return f"📋 Средний интерес. Коммерция: {commercial_score}, Вирус: {viral_score} - для справки"
        else:
            return f"❌ Низкий интерес. Коммерция: {commercial_score}, Вирус: {viral_score} - пропустить"
            
    def _create_empty_analysis(self, reason: str) -> SmartAnalysis:
        """Пустой анализ"""
        return SmartAnalysis(
            total_score=0,
            commercial_score=0,
            viral_score=0,
            business_potential="❌ Нет потенциала",
            target_margin="Неопределена",
            sales_speed="Неопределена", 
            target_audience="Неопределена",
            viral_potential="❌ Нет потенциала",
            engagement_level="Низкий",
            content_type="Неопределен",
            sharing_probability="Низкая",
            car_highlights=[],
            content_highlights=[],
            action_plan="⏭️ Пропустить",
            recommendation=reason
        )
