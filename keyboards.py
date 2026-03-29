"""Инлайн-клавиатуры для бота."""

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_keyboard(is_admin: bool = False) -> InlineKeyboardMarkup:
    """Создает главное меню пользователя."""
    kb = InlineKeyboardBuilder()
    kb.button(text="Записаться", callback_data="menu:book")
    kb.button(text="Портфолио", callback_data="menu:portfolio")
    kb.button(text="Связаться с мастером", callback_data="menu:contact")
    if is_admin:
        kb.button(text="Админ-панель", callback_data="menu:admin")
    kb.adjust(1)
    return kb.as_markup()


def portfolio_categories_keyboard() -> InlineKeyboardMarkup:
    """Создает меню категорий портфолио."""
    kb = InlineKeyboardBuilder()
    kb.button(text="Nude", callback_data="portfolio:nude")
    kb.button(text="Red", callback_data="portfolio:red")
    kb.button(text="Design", callback_data="portfolio:design")
    kb.button(text="Назад", callback_data="menu:back")
    kb.adjust(2, 1, 1)
    return kb.as_markup()


def booking_dates_keyboard(
    dates: list[str],
    page: int = 0,
    page_size: int = 7,
) -> InlineKeyboardMarkup:
    """Создает пагинированный список доступных дат."""
    kb = InlineKeyboardBuilder()
    start = page * page_size
    end = start + page_size
    page_dates = dates[start:end]

    for day in page_dates:
        kb.button(text=day, callback_data=f"book:date:{day}")

    nav_row = []
    if page > 0:
        nav_row.append(("⬅️", f"book:page:{page - 1}"))
    if end < len(dates):
        nav_row.append(("➡️", f"book:page:{page + 1}"))
    for text, data in nav_row:
        kb.button(text=text, callback_data=data)

    kb.button(text="Отмена", callback_data="book:cancel")
    kb.adjust(1)
    return kb.as_markup()


def admin_menu_keyboard() -> InlineKeyboardMarkup:
    """Создает меню администратора."""
    kb = InlineKeyboardBuilder()
    kb.button(text="Заблокировать дату", callback_data="admin:block")
    kb.button(text="Разблокировать дату", callback_data="admin:unblock")
    kb.button(text="Показать записи", callback_data="admin:appointments")
    kb.adjust(1)
    return kb.as_markup()


def admin_dates_keyboard(
    dates: list[str],
    action: str,
    page: int = 0,
    page_size: int = 7,
) -> InlineKeyboardMarkup:
    """Создает список дат для действий администратора."""
    kb = InlineKeyboardBuilder()
    start = page * page_size
    end = start + page_size
    page_dates = dates[start:end]

    for day in page_dates:
        kb.button(text=day, callback_data=f"admin:{action}:date:{day}")

    if page > 0:
        kb.button(text="⬅️", callback_data=f"admin:{action}:page:{page - 1}")
    if end < len(dates):
        kb.button(text="➡️", callback_data=f"admin:{action}:page:{page + 1}")

    kb.button(text="Назад", callback_data="admin:menu")
    kb.adjust(1)
    return kb.as_markup()
