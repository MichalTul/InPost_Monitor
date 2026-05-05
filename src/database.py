import sqlite3
import os
import logging

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "..", "paczkomaty.db")
logger = logging.getLogger(__name__)

def connect_db():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    except sqlite3.OperationalError as exc:
        logger.error("Cannot connect to database at %s: %s", DB_PATH, exc)
        raise
    except sqlite3.DatabaseError as exc:
        logger.error("Database error while connecting: %s", exc)
        raise

def create_table():
    conn = None
    try:
        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute(("""
            CREATE TABLE IF NOT EXISTS points (
                name TEXT NOT NULL PRIMARY KEY,
                city TEXT NOT NULL,
                province TEXT,
                status TEXT NOT NULL,
                locker_availability_a TEXT NOT NULL,
                locker_availability_b TEXT NOT NULL,
                locker_availability_c TEXT NOT NULL,
                is_247 BOOLEAN NOT NULL,
                has_easy_access BOOLEAN NOT NULL,
                last_seen DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))

        cursor.execute("""CREATE INDEX IF NOT EXISTS idx_status ON points(status)""")
        cursor.execute("""CREATE INDEX IF NOT EXISTS idx_points_name ON points(name)""")

        conn.commit()
    except sqlite3.OperationalError as exc:
        logger.error("Operational error while creating points table: %s", exc)
        if conn:
            conn.rollback()
        raise
    except sqlite3.DatabaseError as exc:
        logger.error("Database error while creating points table: %s", exc)
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()

def create_table_change():
    conn = None
    try:
        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute(("""
            CREATE TABLE IF NOT EXISTS points_change (
                id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                points_name TEXT NOT NULL,
                field_name TEXT NOT NULL,
                old_value TEXT NOT NULL,
                new_value TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (points_name) REFERENCES points(name)
            )
        """))

        cursor.execute("""CREATE INDEX IF NOT EXISTS idx_points_name ON points_change(points_name)""")
        cursor.execute("""CREATE INDEX IF NOT EXISTS idx_change_time ON points_change(created_at)""")
        cursor.execute("""CREATE INDEX IF NOT EXISTS idx_change_field ON points_change(field_name)""")

        conn.commit()
    except sqlite3.OperationalError as exc:
        logger.error("Operational error while creating points_change table: %s", exc)
        if conn:
            conn.rollback()
        raise
    except sqlite3.DatabaseError as exc:
        logger.error("Database error while creating points_change table: %s", exc)
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()