import sqlite3
import json
import time

class EventBuffer:
    def __init__(self, db_path: str, max_size: int = 10000):
        self.db_path = db_path
        self.max_size = max_size
        self._init_db()
        
    def _get_conn(self):
        return sqlite3.connect(self.db_path)
        
    def _init_db(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY,
                    data TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at REAL,
                    attempts INTEGER DEFAULT 0
                )
            ''')
            conn.commit()
            
    def enqueue(self, event_id: str, event_data: dict) -> bool:
        # Enforce max size by deleting oldest pending if needed
        with self._get_conn() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM events WHERE status = 'pending'")
            count = cursor.fetchone()[0]
            
            if count >= self.max_size:
                # Delete oldest pending event
                cursor.execute('''
                    DELETE FROM events 
                    WHERE id IN (
                        SELECT id FROM events 
                        WHERE status = 'pending' 
                        ORDER BY created_at ASC 
                        LIMIT 1
                    )
                ''')
                
            cursor.execute('''
                INSERT INTO events (id, data, created_at)
                VALUES (?, ?, ?)
            ''', (event_id, json.dumps(event_data), time.time()))
            conn.commit()
        return True
        
    def dequeue(self, batch_size: int = 50) -> list[tuple[str, dict]]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, data FROM events 
                WHERE status = 'pending' 
                ORDER BY created_at ASC 
                LIMIT ?
            ''', (batch_size,))
            
            rows = cursor.fetchall()
            events = []
            for row in rows:
                event_id, data_str = row
                events.append((event_id, json.loads(data_str)))
                cursor.execute('UPDATE events SET attempts = attempts + 1 WHERE id = ?', (event_id,))
                
            conn.commit()
            return events
            
    def acknowledge(self, event_id: str):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
            conn.commit()
            
    def get_depth(self) -> int:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM events WHERE status = 'pending'")
            return cursor.fetchone()[0]
            
    def get_failed_count(self) -> int:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM events WHERE attempts > 0")
            return cursor.fetchone()[0]
            
    def cleanup_old(self, max_age_hours: int = 24):
        cutoff_time = time.time() - (max_age_hours * 3600)
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM events WHERE created_at < ?", (cutoff_time,))
            conn.commit()
