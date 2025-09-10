"""
Улучшенный анализатор постов с расширенной системой оценки
"""

import re
import logging
from typing import Dict, Tuple, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class PostAnalysis:
    score: int
    keywords: Dict[str, List[str]]
    factors: Dict[str, int]
    recommendation: str
    confidence: float
    commercial_potential: str
    tags: List[str]
    price_info: Dict
    contact_info: Dict

class EnhancedPostAnalyzer:
    def __init__(self):
        # Расширенные ключевые слова с весами
        self.keywords_config = {
            'premium_brands': {
                'keywords': ['genesis', 'lexus', 'infiniti', 'acura', 'bmw', 'mercedes', 'audi', 'porsche'],
                'weight': 5,
                'category': '🏆 Премиум бренды'
            },
            'popular_brands': {
                'keywords': ['hyundai', 'kia', 'toyota', 'honda', 'nissan', 'mazda', 'subaru'],
                'weight': 4,
                'category': '🚗 Популярные бренды'
            },
            'korean_brands': {
                'keywords': ['hyundai', 'kia', 'genesis', 'ssangyong', 'daewoo'],
                'weight': 3,
                'category': '🇰🇷 Корейские бренды'
            },
            'price_indicators': {
                'keywords': ['цена', 'руб', 'рублей', '$', 'долларов', '₩', 'вон', 'стоимость', 'млн', 'тысяч'],
                'weight': 3,
                'category': '💰 Ценовые индикаторы'
            },
            'action_strong': {
                'keywords': ['заказать', 'купить', 'звоните', 'пишите', 'бронируйте', 'продам', 'продается'],
                'weight': 3,
                'category': '📞 Призывы к действию'
            },
            'quality_indicators': {
                'keywords': ['новый', 'идеальное', 'без дтп', 'один владелец', 'оригинал', 'состояние', 'пробег'],
                'weight': 2,
                'category': '⭐ Показатели качества'
            },
            'urgency': {
                'keywords': ['срочно', 'сегодня', 'быстро', 'ограниченно', 'последний'],
                'weight': 2,
                'category': '🔥 Срочность'
            },
            'technical': {
                'keywords': ['двигатель', 'коробка', 'л.с.', 'привод', 'комплектация', 'опции', 'год'],
                'weight': 1,
                'category': '🔧 Технические характеристики'
            }
        }
        
        # Негативные факторы
        self.negative_keywords = ['битый', 'дтп', 'авария', 'проблемы', 'ремонт', 'поломка']
        
        # Паттерны для извлечения данных
        self.patterns = {
            'phone': r'\+?[78]\d{10}',
            'telegram': r'@\w+',
            'year': r'20\d{2}|19\d{2}',
            'price_rub': r'\d+(?:\s*\d+)*\s*(?:руб|рублей|р\.)',
            'price_usd': r'\d+(?:\s*\d+)*\s*(?:\$|долларов)',
            'mileage': r'\d+\s*(?:км|тыс)',
        }
        
    def analyze_post(self, text: str) -> PostAnalysis:
        """Основной метод анализа поста"""
        if not text or len(text.strip()) < 20:
            return self._create_empty_analysis("Слишком короткий пост")
            
        text_lower = text.lower()
        
        # Базовый анализ ключевых слов
        score, keywords, factors = self._analyze_keywords(text_lower)
        
        # Анализ структуры
        structure_score, structure_factors = self._analyze_structure(text)
        score += structure_score
        factors.update(structure_factors)
        
        # Извлечение данных
        price_info = self._extract_price_info(text)
        contact_info = self._extract_contact_info(text)
        
        # Бонусы за полноту информации
        if price_info:
            score += 2
            factors['Указана цена'] = 2
        if contact_info:
            score += 3
            factors['Есть контакты'] = 3
            
        # Негативные факторы
        negative_count = sum(1 for word in self.negative_keywords if word in text_lower)
        if negative_count > 0:
            penalty = negative_count * 2
            score -= penalty
            factors[f'Негативные факторы ({negative_count})'] = -penalty
            
        # Генерация результатов
        recommendation = self._generate_recommendation(score)
        confidence = self._calculate_confidence(score, keywords, len(text))
        commercial_potential = self._assess_commercial_potential(score, contact_info)
        tags = self._generate_tags(keywords, price_info, contact_info)
        
        return PostAnalysis(
            score=max(0, score),
            keywords=keywords,
            factors=factors,
            recommendation=recommendation,
            confidence=confidence,
            commercial_potential=commercial_potential,
            tags=tags,
            price_info=price_info,
            contact_info=contact_info
        )
        
    def _analyze_keywords(self, text_lower: str) -> Tuple[int, Dict, Dict]:
        """Анализ ключевых слов"""
        score = 0
        found_keywords = {}
        factors = {}
        
        for category, config in self.keywords_config.items():
            found_in_category = []
            
            for keyword in config['keywords']:
                if keyword in text_lower:
                    found_in_category.append(keyword)
                    
            if found_in_category:
                found_keywords[category] = found_in_category
                category_score = len(found_in_category) * config['weight']
                factors[config['category']] = category_score
                score += category_score
                
        return score, found_keywords, factors
        
    def _analyze_structure(self, text: str) -> Tuple[int, Dict]:
        """Анализ структуры поста"""
        score = 0
        factors = {}
        
        # Длина текста
        text_length = len(text)
        if text_length > 300:
            score += 3
            factors['Подробное описание'] = 3
        elif text_length > 150:
            score += 2
            factors['Достаточное описание'] = 2
        elif text_length > 80:
            score += 1
            factors['Краткое описание'] = 1
            
        # Структурированность (переносы строк)
        lines = text.split('\n')
        if len(lines) >= 3:
            score += 1
            factors['Хорошая структура'] = 1
            
        # Наличие цифр (характеристики, цены, годы)
        numbers = re.findall(r'\d+', text)
        if len(numbers) >= 3:
            score += 2
            factors['Много данных'] = 2
        elif len(numbers) >= 1:
            score += 1
            factors['Есть данные'] = 1
            
        # Эмодзи (привлекают внимание)
        car_emojis = ['🚗', '🚙', '🚘', '🏎️', '💰', '⭐', '🔥']
        emoji_count = sum(text.count(emoji) for emoji in car_emojis)
        if emoji_count > 0:
            score += 1
            factors['Автомобильные эмодзи'] = 1
            
        return score, factors
        
    def _extract_price_info(self, text: str) -> Dict:
        """Извлечение ценовой информации"""
        price_info = {}
        
        # Рубли
        rub_matches = re.findall(self.patterns['price_rub'], text)
        if rub_matches:
            price_info['rub_found'] = len(rub_matches)
            
        # Доллары
        usd_matches = re.findall(self.patterns['price_usd'], text)
        if usd_matches:
            price_info['usd_found'] = len(usd_matches)
            
        return price_info
        
    def _extract_contact_info(self, text: str) -> Dict:
        """Извлечение контактной информации"""
        contact_info = {}
        
        # Телефоны
        phones = re.findall(self.patterns['phone'], text)
        if phones:
            contact_info['phones'] = len(phones)
            
        # Telegram
        telegrams = re.findall(self.patterns['telegram'], text.lower())
        if telegrams:
            contact_info['telegram'] = len(telegrams)
            
        # Мессенджеры
        messengers = []
        if 'whatsapp' in text.lower() or 'ватсап' in text.lower():
            messengers.append('whatsapp')
        if 'viber' in text.lower() or 'вайбер' in text.lower():
            messengers.append('viber')
            
        if messengers:
            contact_info['messengers'] = messengers
            
        return contact_info
        
    def _generate_recommendation(self, score: int) -> str:
        """Генерация рекомендации"""
        if score >= 20:
            return "🔥 Превосходный пост! Высокий коммерческий потенциал!"
        elif score >= 15:
            return "⭐ Отличный пост! Рекомендуется к публикации."
        elif score >= 10:
            return "✅ Хороший пост. Можно публиковать."
        elif score >= 6:
            return "⚠️ Средний пост. Желательно отредактировать."
        elif score >= 3:
            return "❓ Слабый пост. Требует улучшений."
        else:
            return "❌ Низкое качество. Не рекомендуется."
            
    def _calculate_confidence(self, score: int, keywords: Dict, text_length: int) -> float:
        """Расчет уверенности в оценке"""
        confidence = 0.5
        
        # Количество категорий ключевых слов
        keyword_categories = len(keywords)
        confidence += min(keyword_categories * 0.1, 0.3)
        
        # Длина текста
        if text_length > 200:
            confidence += 0.2
        elif text_length > 100:
            confidence += 0.1
            
        # Высокая оценка = высокая уверенность
        if score >= 15:
            confidence += 0.2
        elif score >= 10:
            confidence += 0.1
            
        return min(1.0, confidence)
        
    def _assess_commercial_potential(self, score: int, contact_info: Dict) -> str:
        """Оценка коммерческого потенциала"""
        if score >= 15 and contact_info:
            return "Очень высокий"
        elif score >= 10 and contact_info:
            return "Высокий"
        elif score >= 6:
            return "Средний"
        elif score >= 3:
            return "Низкий"
        else:
            return "Очень низкий"
            
    def _generate_tags(self, keywords: Dict, price_info: Dict, contact_info: Dict) -> List[str]:
        """Генерация тегов"""
        tags = []
        
        if 'premium_brands' in keywords:
            tags.append('премиум')
        if 'korean_brands' in keywords:
            tags.append('корея')
        if price_info:
            tags.append('цена-указана')
        if contact_info:
            tags.append('есть-контакты')
        if 'urgency' in keywords:
            tags.append('срочно')
            
        return tags[:5]
        
    def _create_empty_analysis(self, reason: str) -> PostAnalysis:
        """Создание пустого анализа"""
        return PostAnalysis(
            score=0,
            keywords={},
            factors={},
            recommendation=reason,
            confidence=0.0,
            commercial_potential="Очень низкий",
            tags=[],
            price_info={},
            contact_info={}
        )