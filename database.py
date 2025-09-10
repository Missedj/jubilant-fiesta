"""
Модуль работы с базой данных SQLite
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import Optional, List, Dict, Tuple
from contextlib import contextmanager

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str = 'scraper_bot.db'):
        self.db_path = db_path
        
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для работы с БД"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Возвращать строки как словари
        try:
            yield conn
        finally:
            conn.close()
            
    def init_database(self):
        """Инициализация базы данных"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Таблица постов для модерации
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS moderation_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id TEXT NOT NULL,
                    message_id INTEGER NOT NULL,
                    original_text TEXT NOT NULL,
                    edited_text TEXT,
                    score INTEGER NOT NULL,
                    keywords_found TEXT,
                    analysis_data TEXT,
                    media_info TEXT,
                    source_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    admin_decision TEXT,
                    admin_comment TEXT,
                    published_at TIMESTAMP,
                    UNIQUE(channel_id, message_id)
                )
            ''')
            
            # Таблица обработанных постов (для избежания дублей)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS processed_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id TEXT NOT NULL,
                    message_id INTEGER NOT NULL,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id, message_id)
                )
            ''')
            
            # Таблица аналитики и статистики
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analytics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    event_data TEXT,
                    post_id INTEGER,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица настроек бота
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bot_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица истории сканирования
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id TEXT NOT NULL,
                    posts_found INTEGER DEFAULT 0,
                    posts_queued INTEGER DEFAULT 0,
                    errors_count INTEGER DEFAULT 0,
                    scan_duration REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            logger.info("✅ База данных инициализирована")
            
    def save_post_for_moderation(self, channel: str, message_id: int, text: str, 
                               score: int, keywords: Dict, analysis: any) -> int:
        """Сохранение поста в очередь модерации"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            try:
                cursor.execute('''
                    INSERT INTO moderation_queue 
                    (channel_id, message_id, original_text, score, keywords_found, analysis_data)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    channel, 
                    message_id, 
                    text, 
                    score, 
                    json.dumps(keywords, ensure_ascii=False),
                    json.dumps({
                        'score': analysis.score,
                        'factors': analysis.factors,
                        'recommendation': analysis.recommendation,
                        'confidence': analysis.confidence
                    }, ensure_ascii=False)
                ))
                
                post_id = cursor.lastrowid
                conn.commit()
                
                # Записываем в обработанные
                self.mark_post_processed(channel, message_id)
                
                logger.info(f"✅ Пост сохранен для модерации: ID {post_id}")
                return post_id
                
            except sqlite3.IntegrityError:
                logger.warning(f"⚠️ Пост {channel}/{message_id} уже существует")
                return 0
                
    def mark_post_processed(self, channel: str, message_id: int):
        """Отметка поста как обработанного"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR IGNORE INTO processed_posts (channel_id, message_id)
                VALUES (?, ?)
            ''', (channel, message_id))
            
            conn.commit()
            
    def is_post_processed(self, channel: str, message_id: int) -> bool:
        """Проверка, был ли пост уже обработан"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 1 FROM processed_posts 
                WHERE channel_id = ? AND message_id = ?
            ''', (channel, message_id))
            
            return cursor.fetchone() is not None
            
    def get_pending_posts(self, limit: int = 10) -> List[Dict]:
        """Получение постов на модерации"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM moderation_queue 
                WHERE status = 'pending'
                ORDER BY score DESC, created_at DESC
                LIMIT ?
            ''', (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
            
    def get_post_by_id(self, post_id: int) -> Optional[Dict]:
        """Получение поста по ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM moderation_queue WHERE id = ?
            ''', (post_id,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
            
    def update_post_status(self, post_id: int, status: str, 
                          decision: str = None, comment: str = None):
        """Обновление статуса поста"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            update_fields = ['status = ?']
            params = [status]
            
            if decision:
                update_fields.append('admin_decision = ?')
                params.append(decision)
                
            if comment:
                update_fields.append('admin_comment = ?')
                params.append(comment)
                
            if status == 'published':
                update_fields.append('published_at = ?')
                params.append(datetime.now())
                
            params.append(post_id)
            
            cursor.execute(f'''
                UPDATE moderation_queue 
                SET {', '.join(update_fields)}
                WHERE id = ?
            ''', params)
            
            conn.commit()
            
            # Записываем в аналитику
            self.log_analytics('post_status_change', {
                'post_id': post_id,
                'status': status,
                'decision': decision
            })
            
    def update_post_text(self, post_id: int, edited_text: str):
        """Обновление текста поста"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE moderation_queue 
                SET edited_text = ?
                WHERE id = ?
            ''', (edited_text, post_id))
            
            conn.commit()
            
    def get_statistics(self) -> Dict:
        """Получение статистики"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Общая статистика
            cursor.execute('SELECT COUNT(*) FROM moderation_queue WHERE status = "pending"')
            pending_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM moderation_queue WHERE status = "approved"')
            approved_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM moderation_queue WHERE status = "rejected"')
            rejected_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM moderation_queue WHERE status = "published"')
            published_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT AVG(score) FROM moderation_queue')
            avg_score = cursor.fetchone()[0] or 0
            
            # Статистика по каналам
            cursor.execute('''
                SELECT channel_id, COUNT(*) as count, AVG(score) as avg_score
                FROM moderation_queue 
                GROUP BY channel_id
                ORDER BY count DESC
            ''')
            channel_stats = [dict(row) for row in cursor.fetchall()]
            
            # Топ ключевые слова
            cursor.execute('''
                SELECT keywords_found FROM moderation_queue 
                WHERE status = "approved" AND keywords_found IS NOT NULL
            ''')
            
            keyword_stats = {}
            for row in cursor.fetchall():
                try:
                    keywords = json.loads(row[0])
                    for category, words in keywords.items():
                        if category not in keyword_stats:
                            keyword_stats[category] = {}
                        for word in words:
                            keyword_stats[category][word] = keyword_stats[category].get(word, 0) + 1
                except:
                    continue
                    
            return {
                'pending': pending_count,
                'approved': approved_count,
                'rejected': rejected_count,
                'published': published_count,
                'total': pending_count + approved_count + rejected_count,
                'avg_score': round(avg_score, 1),
                'approval_rate': round(approved_count / max(approved_count + rejected_count, 1) * 100, 1),
                'channels': channel_stats,
                'keywords': keyword_stats
            }
            
    def log_analytics(self, event_type: str, event_data: Dict, post_id: int = None):
        """Запись события в аналитику"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO analytics (event_type, event_data, post_id)
                VALUES (?, ?, ?)
            ''', (event_type, json.dumps(event_data, ensure_ascii=False), post_id))
            
            conn.commit()
            
    def log_scan_result(self, channel_id: str, posts_found: int, 
                       posts_queued: int, errors_count: int, duration: float):
        """Запись результата сканирования"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO scan_history 
                (channel_id, posts_found, posts_queued, errors_count, scan_duration)
                VALUES (?, ?, ?, ?, ?)
            ''', (channel_id, posts_found, posts_queued, errors_count, duration))
            
            conn.commit()
            
    def cleanup_old_data(self, days: int = 30):
        """Очистка старых данных"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Удаляем старые обработанные посты
            cursor.execute('''
                DELETE FROM processed_posts 
                WHERE processed_at < datetime('now', '-{} days')
            '''.format(days))
            
            # Удаляем старую аналитику
            cursor.execute('''
                DELETE FROM analytics 
                WHERE timestamp < datetime('now', '-{} days')
            '''.format(days))
            
            conn.commit()
            logger.info(f"🧹 Очищены данные старше {days} дней")