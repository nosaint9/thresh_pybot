from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_styles_keyboard(is_pro: bool = False) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text="🩸 SILHOUETTE", callback_data="style_silhouette"),
            InlineKeyboardButton(text="📠 XEROX / DIRT", callback_data="style_xerox"),
        ],
        [
            InlineKeyboardButton(text="⚡ RGB GLITCH", callback_data="style_glitch"),
            InlineKeyboardButton(text="🔥 THERMAL", callback_data="style_thermal"),
        ],
    ]

    if is_pro:
        buttons.append([
            InlineKeyboardButton(text="🧬 PIXEL SORT", callback_data="style_pixelsort"),
            InlineKeyboardButton(text="💿 CHROME", callback_data="style_chrome"),
        ])
        buttons.append([
            InlineKeyboardButton(text="📼 VHS 90s", callback_data="style_vhs"),
        ])
    else:
        buttons.append([
            InlineKeyboardButton(text="💎 THRRESHBOT PRO", callback_data="pro_info"),
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_colors_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text="🩸 Red", callback_data="color_A5000F"),
            InlineKeyboardButton(text="🖤 Black", callback_data="color_0A0A0A"),
            InlineKeyboardButton(text="🤍 White", callback_data="color_F0F0F0"),
        ],
        [
            InlineKeyboardButton(text="☣️ Acid Green", callback_data="color_19FF14"),
            InlineKeyboardButton(text="🔮 Dark Purple", callback_data="color_3B0066"),
            InlineKeyboardButton(text="🧊 Ice Blue", callback_data="color_0055FF"),
        ],
        [
            InlineKeyboardButton(text="🎨 Свой HEX", callback_data="color_custom"),
            InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_styles"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_pro_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text="⭐ Оплатить PRO (1 месяц)", callback_data="pro_buy"),
        ],
        [
            InlineKeyboardButton(text="⬅️ Назад к фильтрам", callback_data="back_to_styles"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
