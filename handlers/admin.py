"""Административные обработчики."""

from __future__ import annotations

from datetime import date, timedelta

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

import database
from config import Config
from keyboards import admin_dates_keyboard, admin_menu_keyboard


router = Router(name="admin")


def is_admin_user(user_id: int, username: str | None, config: Config) -> bool:
    """Проверяет, что пользователь является администратором."""
    if user_id in config.admin_ids:
        return True
    if not username:
        return False
    return username.lower() in config.admin_usernames


def _future_dates(days_ahead: int = 30) -> list[str]:
    """Формирует список ближайших дат для админ-действий."""
    base = date.today()
    return [(base + timedelta(days=offset)).isoformat() for offset in range(days_ahead)]


@router.message(F.text == "/admin")
async def admin_menu(message: Message, config: Config) -> None:
    """Открывает админ-панель для мастера."""
    if not is_admin_user(message.from_user.id, message.from_user.username, config):
        await message.answer("У вас нет доступа к админ-панели.")
        return

    await message.answer("Админ-панель:", reply_markup=admin_menu_keyboard())


@router.callback_query(F.data == "admin:menu")
async def admin_menu_callback(callback: CallbackQuery, config: Config) -> None:
    """Возвращает администратора в главное меню панели."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    await callback.message.edit_text("Админ-панель:", reply_markup=admin_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:block")
async def admin_block_menu(callback: CallbackQuery, config: Config) -> None:
    """Показывает список дат для блокировки."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return

    all_dates = _future_dates()
    blocked = database.get_blocked_dates()
    dates = [d for d in all_dates if d not in blocked]
    if not dates:
        await callback.message.edit_text("Нет доступных дат для блокировки.", reply_markup=admin_menu_keyboard())
        await callback.answer()
        return

    await callback.message.edit_text(
        "Выберите дату для блокировки:",
        reply_markup=admin_dates_keyboard(dates=dates, action="block", page=0),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:block:page:"))
async def admin_block_paginate(callback: CallbackQuery, config: Config) -> None:
    """Переключает страницы дат для блокировки."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return

    page = int(callback.data.split(":")[3])
    all_dates = _future_dates()
    blocked = database.get_blocked_dates()
    dates = [d for d in all_dates if d not in blocked]
    await callback.message.edit_reply_markup(
        reply_markup=admin_dates_keyboard(dates=dates, action="block", page=page),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:block:date:"))
async def admin_block_date(callback: CallbackQuery, config: Config) -> None:
    """Блокирует выбранную дату и обновляет меню."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return

    booking_date = callback.data.split(":")[3]
    if database.block_date(booking_date):
        await callback.answer("Дата заблокирована.")
    else:
        await callback.answer("Не удалось заблокировать дату.", show_alert=True)

    await admin_block_menu(callback, config)


@router.callback_query(F.data == "admin:unblock")
async def admin_unblock_menu(callback: CallbackQuery, config: Config) -> None:
    """Показывает список заблокированных дат для разблокировки."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return

    dates = sorted(database.get_blocked_dates())
    if not dates:
        await callback.message.edit_text("Нет заблокированных дат.", reply_markup=admin_menu_keyboard())
        await callback.answer()
        return

    await callback.message.edit_text(
        "Выберите дату для разблокировки:",
        reply_markup=admin_dates_keyboard(dates=dates, action="unblock", page=0),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:unblock:page:"))
async def admin_unblock_paginate(callback: CallbackQuery, config: Config) -> None:
    """Переключает страницы заблокированных дат."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return

    page = int(callback.data.split(":")[3])
    dates = sorted(database.get_blocked_dates())
    await callback.message.edit_reply_markup(
        reply_markup=admin_dates_keyboard(dates=dates, action="unblock", page=page),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:unblock:date:"))
async def admin_unblock_date(callback: CallbackQuery, config: Config) -> None:
    """Разблокирует выбранную дату."""
    if not _is_admin(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return

    booking_date = callback.data.split(":")[3]
    if database.unblock_date(booking_date):
        await callback.answer("Дата разблокирована.")
    else:
        await callback.answer("Дата уже разблокирована.", show_alert=True)

    await admin_unblock_menu(callback, config)


@router.callback_query(F.data == "admin:appointments")
async def admin_show_appointments(callback: CallbackQuery, config: Config) -> None:
    """Показывает список актуальных записей."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return

    appointments = database.list_appointments()
    if not appointments:
        text = "Записей пока нет."
    else:
        lines = ["Ближайшие записи:"]
        for booking_date, name, phone, created_at in appointments:
            lines.append(f"{booking_date} | {name} | {phone} | {created_at[:16]}")
        text = "\n".join(lines)

    await callback.message.edit_text(text, reply_markup=admin_menu_keyboard())
    await callback.answer()
