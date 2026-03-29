"""FSM состояния."""

from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    """Состояния процесса записи."""

    waiting_name = State()
    waiting_phone = State()
    waiting_date = State()
