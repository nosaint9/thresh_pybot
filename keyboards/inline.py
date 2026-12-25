from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_styles_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text="🩸 RED SILHOUETTE (может занять несколько минут)", callback_data="style_red"),
            InlineKeyboardButton(text="📠 XEROX / DIRT", callback_data="style_xerox"),
        ],
        [
            InlineKeyboardButton(text="⚡ RGB GLITCH", callback_data="style_glitch"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
