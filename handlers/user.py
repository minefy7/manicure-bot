"""Пользовательские обработчики."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
)

import database
from config import Config
from handlers.admin import is_admin_user
from keyboards import (
    admin_menu_keyboard,
    booking_dates_keyboard,
    main_menu_keyboard,
    portfolio_categories_keyboard,
)
from states import BookingStates


router = Router(name="user")

PORTFOLIO_MEDIA: dict[str, list[str]] = {
    "nude": [
        "https://picsum.photos/seed/nude1/800/800",
        "https://picsum.photos/seed/nude2/800/800",
    ],
    "red": [
        "https://picsum.photos/seed/red1/800/800",
        "https://picsum.photos/seed/red2/800/800",
    ],
    "design": [
        "https://picsum.photos/seed/design1/800/800",
        "https://picsum.photos/seed/design2/800/800",
    ],
}


def _contact_keyboard(master_username: str) -> InlineKeyboardMarkup:
    """Создает кнопку для связи с мастером."""
    username = master_username.lstrip("@")
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Написать мастеру", url=f"https://t.me/{username}")],
            [InlineKeyboardButton(text="Назад", callback_data="menu:back")],
        ]
    )


@router.message(F.text == "/start")
async def cmd_start(message: Message, config: Config) -> None:
    """Показывает главное меню после команды /start."""
    is_admin = is_admin_user(message.from_user.id, message.from_user.username, config)
    await message.answer(
        "Привет! Я бот мастера маникюра. Выберите действие:",
        reply_markup=main_menu_keyboard(is_admin=is_admin),
    )


@router.callback_query(F.data == "menu:back")
async def back_to_menu(callback: CallbackQuery, state: FSMContext, config: Config) -> None:
    """Возвращает пользователя в главное меню."""
    await state.clear()
    is_admin = is_admin_user(callback.from_user.id, callback.from_user.username, config)
    await callback.message.edit_text(
        "Главное меню:",
        reply_markup=main_menu_keyboard(is_admin=is_admin),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:admin")
async def open_admin_from_menu(callback: CallbackQuery, config: Config) -> None:
    """Открывает админ-панель из главного меню для администратора."""
    if not is_admin_user(callback.from_user.id, callback.from_user.username, config):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    await callback.message.edit_text("Админ-панель:", reply_markup=admin_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "menu:portfolio")
async def show_portfolio_menu(callback: CallbackQuery) -> None:
    """Открывает меню категорий портфолио."""
    await callback.message.edit_text(
        "Выберите категорию работ:",
        reply_markup=portfolio_categories_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("portfolio:"))
async def send_portfolio(callback: CallbackQuery) -> None:
    """Отправляет фото из выбранной категории портфолио."""
    category = callback.data.split(":")[1]
    photos = PORTFOLIO_MEDIA.get(category, [])
    if not photos:
        await callback.answer("Для этой категории пока нет фото.", show_alert=True)
        return

    if len(photos) == 1:
        await callback.message.answer_photo(photos[0], caption=f"Категория: {category.title()}")
    else:
        media = [InputMediaPhoto(media=url) for url in photos]
        await callback.message.answer_media_group(media=media)
    await callback.answer()


@router.callback_query(F.data == "menu:book")
async def start_booking(callback: CallbackQuery, state: FSMContext) -> None:
    """Запускает процесс записи и запрашивает имя."""
    await state.set_state(BookingStates.waiting_name)
    await callback.message.edit_text("Введите ваше имя:")
    await callback.answer()


@router.message(BookingStates.waiting_name)
async def process_name(message: Message, state: FSMContext) -> None:
    """Сохраняет имя и запрашивает номер телефона."""
    await state.update_data(name=message.text.strip())
    await state.set_state(BookingStates.waiting_phone)
    await message.answer("Введите номер телефона (например, +79990001122):")


@router.message(BookingStates.waiting_phone)
async def process_phone(message: Message, state: FSMContext, config: Config) -> None:
    """Сохраняет телефон и предлагает выбрать дату."""
    phone = message.text.strip()
    await state.update_data(phone=phone)
    await state.set_state(BookingStates.waiting_date)
    await _show_dates(message, page=0, config=config)


async def _show_dates(message: Message, page: int, config: Config) -> None:
    """Показывает пользователю список доступных дат."""
    dates = database.get_available_dates()
    if not dates:
        is_admin = is_admin_user(message.from_user.id, message.from_user.username, config)
        await message.answer(
            "Свободных дат пока нет. Попробуйте позже.",
            reply_markup=main_menu_keyboard(is_admin=is_admin),
        )
        return
    await message.answer(
        "Выберите дату:",
        reply_markup=booking_dates_keyboard(dates=dates, page=page),
    )


@router.callback_query(F.data.startswith("book:page:"), BookingStates.waiting_date)
async def paginate_dates(callback: CallbackQuery, config: Config) -> None:
    """Переключает страницу со списком доступных дат."""
    page = int(callback.data.split(":")[2])
    dates = database.get_available_dates()
    if not dates:
        is_admin = is_admin_user(callback.from_user.id, callback.from_user.username, config)
        await callback.message.edit_text(
            "Свободных дат пока нет.",
            reply_markup=main_menu_keyboard(is_admin=is_admin),
        )
        await callback.answer()
        return

    await callback.message.edit_reply_markup(
        reply_markup=booking_dates_keyboard(dates=dates, page=page),
    )
    await callback.answer()


@router.callback_query(F.data == "book:cancel", BookingStates.waiting_date)
async def cancel_booking(callback: CallbackQuery, state: FSMContext, config: Config) -> None:
    """Отменяет процесс записи и очищает FSM."""
    await state.clear()
    is_admin = is_admin_user(callback.from_user.id, callback.from_user.username, config)
    await callback.message.edit_text(
        "Запись отменена.",
        reply_markup=main_menu_keyboard(is_admin=is_admin),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("book:date:"), BookingStates.waiting_date)
async def confirm_booking(callback: CallbackQuery, state: FSMContext, config: Config) -> None:
    """Создает запись на выбранную дату и уведомляет администратора."""
    booking_date = callback.data.split(":")[2]
    data = await state.get_data()
    name = data.get("name")
    phone = data.get("phone")
    if not name or not phone:
        await state.clear()
        is_admin = is_admin_user(callback.from_user.id, callback.from_user.username, config)
        await callback.message.edit_text(
            "Ошибка сессии. Начните заново.",
            reply_markup=main_menu_keyboard(is_admin=is_admin),
        )
        await callback.answer()
        return

    is_created = database.create_appointment(
        user_id=callback.from_user.id,
        user_name=name,
        user_phone=phone,
        booking_date=booking_date,
    )

    if not is_created:
        await callback.answer("Дата уже занята или заблокирована.", show_alert=True)
        dates = database.get_available_dates()
        is_admin = is_admin_user(callback.from_user.id, callback.from_user.username, config)
        await callback.message.edit_reply_markup(
            reply_markup=booking_dates_keyboard(dates=dates, page=0)
            if dates
            else main_menu_keyboard(is_admin=is_admin)
        )
        return

    await state.clear()
    is_admin = is_admin_user(callback.from_user.id, callback.from_user.username, config)
    await callback.message.edit_text(
        f"Готово! Вы записаны на {booking_date}.\nМастер скоро свяжется с вами.",
        reply_markup=main_menu_keyboard(is_admin=is_admin),
    )
    await callback.answer("Запись подтверждена!")

    for admin_id in config.admin_ids:
        try:
            await callback.bot.send_message(
                admin_id,
                (
                    "Новая запись:\n"
                    f"Имя: {name}\n"
                    f"Телефон: {phone}\n"
                    f"Дата: {booking_date}\n"
                    f"User ID: {callback.from_user.id}"
                ),
            )
        except Exception:
            pass


@router.callback_query(F.data == "menu:contact")
async def contact_master(callback: CallbackQuery, config: Config) -> None:
    """Показывает кнопку для прямой связи с мастером."""
    await callback.message.edit_text(
        "Для связи нажмите кнопку ниже:",
        reply_markup=_contact_keyboard(config.master_username),
    )
    await callback.answer()
