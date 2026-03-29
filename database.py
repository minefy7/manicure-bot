"""Модуль работы с SQLite."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from typing import Iterator


DB_PATH = "bot_data.sqlite3"


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Создает соединение с БД и гарантирует его закрытие."""
    connection = sqlite3.connect(DB_PATH)
    try:
        yield connection
    finally:
        connection.close()


def init_db() -> None:
    """Создает таблицы для записей и заблокированных дат."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                user_phone TEXT NOT NULL,
                booking_date TEXT NOT NULL UNIQUE,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS blocked_dates (
                booking_date TEXT PRIMARY KEY,
                blocked_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()


def block_date(booking_date: str) -> bool:
    """Блокирует дату, если на нее нет существующей записи."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT 1 FROM appointments WHERE booking_date = ?",
            (booking_date,),
        )
        if cursor.fetchone():
            return False

        cursor.execute(
            "INSERT OR IGNORE INTO blocked_dates(booking_date) VALUES (?)",
            (booking_date,),
        )
        connection.commit()
        return cursor.rowcount > 0


def unblock_date(booking_date: str) -> bool:
    """Снимает блокировку с указанной даты."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM blocked_dates WHERE booking_date = ?",
            (booking_date,),
        )
        connection.commit()
        return cursor.rowcount > 0


def get_blocked_dates() -> set[str]:
    """Возвращает множество заблокированных дат."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT booking_date FROM blocked_dates")
        return {row[0] for row in cursor.fetchall()}


def get_booked_dates() -> set[str]:
    """Возвращает множество уже занятых дат."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT booking_date FROM appointments")
        return {row[0] for row in cursor.fetchall()}


def get_available_dates(days_ahead: int = 21) -> list[str]:
    """Формирует список доступных дат на ближайший период."""
    blocked = get_blocked_dates()
    booked = get_booked_dates()
    unavailable = blocked | booked

    available: list[str] = []
    today = date.today()
    for offset in range(days_ahead):
        day = today + timedelta(days=offset)
        day_str = day.isoformat()
        if day_str in unavailable:
            continue
        available.append(day_str)
    return available


def create_appointment(
    user_id: int,
    user_name: str,
    user_phone: str,
    booking_date: str,
) -> bool:
    """Создает запись, предотвращая двойное бронирование."""
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT 1 FROM blocked_dates WHERE booking_date = ?",
            (booking_date,),
        )
        if cursor.fetchone():
            return False

        cursor.execute(
            "SELECT 1 FROM appointments WHERE booking_date = ?",
            (booking_date,),
        )
        if cursor.fetchone():
            return False

        try:
            cursor.execute(
                """
                INSERT INTO appointments(user_id, user_name, user_phone, booking_date)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, user_name, user_phone, booking_date),
            )
            connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False


def list_appointments(limit: int = 20) -> list[tuple[str, str, str, str]]:
    """Возвращает последние записи для админ-панели."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT booking_date, user_name, user_phone, created_at
            FROM appointments
            ORDER BY booking_date ASC
            LIMIT ?
            """,
            (limit,),
        )
        return cursor.fetchall()
