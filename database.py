"""
数据库操作模块
使用SQLite本地存储
"""
import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional


class Database:
    def __init__(self, db_path: str = "money_tracker.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """初始化数据库表"""
        conn = self._get_conn()
        cursor = conn.cursor()

        # 成员表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            )
        ''')

        # 交易记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('deposit', 'withdraw')),
                amount REAL NOT NULL CHECK(amount > 0),
                note TEXT,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (member_id) REFERENCES members(id)
            )
        ''')

        conn.commit()
        conn.close()

    # ========== 成员操作 ==========

    def add_member(self, name: str) -> bool:
        """添加成员"""
        try:
            conn = self._get_conn()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO members (name, created_at) VALUES (?, ?)",
                (name, datetime.now().isoformat())
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_members(self) -> List[dict]:
        """获取所有成员"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM members ORDER BY created_at")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def delete_member(self, member_id: int) -> bool:
        """删除成员（同时删除其交易记录）"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM transactions WHERE member_id = ?", (member_id,))
        cursor.execute("DELETE FROM members WHERE id = ?", (member_id,))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0

    # ========== 交易操作 ==========

    def add_transaction(self, member_id: int, trans_type: str, amount: float, note: str = "") -> bool:
        """添加交易记录"""
        if trans_type not in ('deposit', 'withdraw'):
            return False
        if amount <= 0:
            return False

        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO transactions (member_id, type, amount, note, timestamp) VALUES (?, ?, ?, ?, ?)",
            (member_id, trans_type, amount, note, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
        return True

    def get_transactions(self, member_id: Optional[int] = None) -> List[dict]:
        """获取交易记录"""
        conn = self._get_conn()
        cursor = conn.cursor()

        if member_id:
            cursor.execute('''
                SELECT t.*, m.name as member_name
                FROM transactions t
                JOIN members m ON t.member_id = m.id
                WHERE t.member_id = ?
                ORDER BY t.timestamp DESC
            ''', (member_id,))
        else:
            cursor.execute('''
                SELECT t.*, m.name as member_name
                FROM transactions t
                JOIN members m ON t.member_id = m.id
                ORDER BY t.timestamp DESC
            ''')

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # ========== 统计查询 ==========

    def get_total_balance(self) -> float:
        """获取总余额"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT
                COALESCE(SUM(CASE WHEN type = 'deposit' THEN amount ELSE 0 END), 0) -
                COALESCE(SUM(CASE WHEN type = 'withdraw' THEN amount ELSE 0 END), 0) as balance
            FROM transactions
        ''')
        result = cursor.fetchone()
        conn.close()
        return result['balance'] if result else 0.0

    def get_member_summary(self, member_id: int) -> dict:
        """获取成员存取汇总"""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT
                COALESCE(SUM(CASE WHEN type = 'deposit' THEN amount ELSE 0 END), 0) as total_deposit,
                COALESCE(SUM(CASE WHEN type = 'withdraw' THEN amount ELSE 0 END), 0) as total_withdraw,
                COUNT(*) as transaction_count
            FROM transactions
            WHERE member_id = ?
        ''', (member_id,))
        result = cursor.fetchone()
        conn.close()
        return dict(result) if result else {'total_deposit': 0, 'total_withdraw': 0, 'transaction_count': 0}