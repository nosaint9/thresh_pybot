from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_admin_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text="➕ Выдать PRO", callback_data="adm_give_pro"),
            InlineKeyboardButton(text="➖ Забрать PRO", callback_data="adm_take_pro"),
        ],
        [
            InlineKeyboardButton(text="👑 Добавить админа", callback_data="adm_add_admin"),
            InlineKeyboardButton(text="🚫 Снять админа", callback_data="adm_del_admin"),
        ],
        [
            InlineKeyboardButton(text="📊 Статистика", callback_data="adm_stats"),
            InlineKeyboardButton(text="📢 Рассылка", callback_data="adm_broadcast"),
        ],
        [
            InlineKeyboardButton(text="❌ Закрыть", callback_data="adm_close"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_admin_cancel_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text="⬅️ Отмена", callback_data="adm_back"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
