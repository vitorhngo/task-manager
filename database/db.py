"""
Módulo de abstração do banco de dados SQLite.
"""
import sqlite3
import os
from pathlib import Path


DB_PATH = Path(__file__).parent / "tasks.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Retorna dicts em vez de tuplas
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_db() -> None:
    """Cria as tabelas necessárias se não existirem."""
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT    NOT NULL,
                email   TEXT    NOT NULL UNIQUE,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS categories (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name  TEXT NOT NULL UNIQUE,
                color TEXT DEFAULT '#6366f1'
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT    NOT NULL,
                description TEXT,
                status      TEXT    NOT NULL DEFAULT 'pending'
                                    CHECK(status IN ('pending','in_progress','done')),
                priority    TEXT    NOT NULL DEFAULT 'medium'
                                    CHECK(priority IN ('low','medium','high')),
                user_id     INTEGER NOT NULL REFERENCES users(id),
                category_id INTEGER REFERENCES categories(id),
                due_date    DATE,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TRIGGER IF NOT EXISTS tasks_updated_at
            AFTER UPDATE ON tasks
            BEGIN
                UPDATE tasks SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END;
        """)

        # Seeds básicos
        conn.execute(
            "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?)",
            ("Trabalho", "#3b82f6"),
        )
        conn.execute(
            "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?)",
            ("Pessoal", "#10b981"),
        )
        conn.execute(
            "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?)",
            ("Estudos", "#f59e0b"),
        )
