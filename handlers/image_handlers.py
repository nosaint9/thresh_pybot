import asyncio
import re
from aiogram import Router, F, Bot
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, BufferedInputFile, LabeledPrice
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards.inline import get_styles_keyboard, get_colors_keyboard, get_pro_keyboard
from services.image_processor import (
    process_xerox,
    process_silhouette,
    process_glitch,
    process_thermal,
)

router = Router()

PROMO_FOOTER = "\n\n👁 Сделано в @rrthresh_bot // ТГК: https://t.me/+S5SJHpPr5vM3YTNi"

class ImageState(StatesGroup):
    waiting_for_style = State()
    waiting_for_color = State()
    waiting_for_custom_hex = State()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🩸 <b>SERIALKILL4 // VISUAL LAB</b>\n\n"
        "Кидай любую фотку — превращу её в обложку или арт.",
        parse_mode="HTML"
    )

@router.message(F.photo)
async def handle_photo(message: Message, state: FSMContext, bot: Bot):
    photo = message.photo[-1]
    file = await bot.get_file(photo.file_id)
    file_io = await bot.download_file(file.file_path)
    
    await state.update_data(image_bytes=file_io.read())
    await state.set_state(ImageState.waiting_for_style)
    
    await message.answer(
        "Выбери стиль обработки:",
        reply_markup=get_styles_keyboard()
    )

@router.callback_query(F.data == "pro_info")
async def show_pro_info(callback: CallbackQuery):
    pro_text = (
        "💎 <b>SERIALKILL4 PRO</b>\n\n"
        "Что откроет подписка:\n"
        "• Генерация без стикера WARNING в углу\n"
        "• Экспорт в максимальном качестве без сжатия (PNG)\n"
        "• Эксклюзивные пресеты (Pixel Sort, Chrome 3D, VHS)\n"
        "• Наложение кастомного текста поверх обложки\n\n"
        "Скоро будет доступно."
    )
    if callback.message.photo:
        await callback.message.edit_caption(
            caption=pro_text,
            reply_markup=get_pro_keyboard(),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text(
            pro_text,
            reply_markup=get_pro_keyboard(),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data == "pro_buy")
async def handle_pro_buy(callback: CallbackQuery):
    await callback.answer("Оплата скоро откроется. Подписывайся на ТГК, чтобы не пропустить!", show_alert=True)

@router.callback_query(F.data == "back_to_styles")
async def back_to_styles(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ImageState.waiting_for_style)
    if callback.message.photo:
        await callback.message.edit_caption(
            caption="Выбери стиль обработки:",
            reply_markup=get_styles_keyboard()
        )
    else:
        await callback.message.edit_text(
            "Выбери стиль обработки:",
            reply_markup=get_styles_keyboard()
        )
    await callback.answer()

@router.callback_query(ImageState.waiting_for_style, F.data == "style_silhouette")
async def choose_silhouette_color(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ImageState.waiting_for_color)
    if callback.message.photo:
        await callback.message.edit_caption(
            caption="Выбери цвет фона для силуэта:",
            reply_markup=get_colors_keyboard()
        )
    else:
        await callback.message.edit_text(
            "Выбери цвет фона для силуэта:",
            reply_markup=get_colors_keyboard()
        )
    await callback.answer()

@router.callback_query(ImageState.waiting_for_color, F.data == "color_custom")
async def ask_custom_hex(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ImageState.waiting_for_custom_hex)
    await callback.message.answer(
        "Отправь HEX-код цвета (например: <code>#FF0055</code> или <code>8A2BE2</code>):",
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(ImageState.waiting_for_custom_hex, F.text)
async def handle_custom_hex(message: Message, state: FSMContext):
    raw_hex = message.text.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", raw_hex):
        await message.answer("❌ Неверный формат. Введи 6 символов HEX (например: <code>#FF0055</code>):", parse_mode="HTML")
        return

    data = await state.get_data()
    image_bytes = data.get("image_bytes")
    if not image_bytes:
        await message.answer("Сначала отправь фото!")
        await state.clear()
        return

    status_msg = await message.answer("⏳ Обработка...")
    result_bytes = await asyncio.to_thread(process_silhouette, image_bytes, raw_hex)
    
    output_file = BufferedInputFile(result_bytes, filename=f"serialkill4_{raw_hex}.jpg")
    await message.answer_photo(
        photo=output_file,
        caption=f"Стиль: <b>SILHOUETTE (#{raw_hex.upper()})</b>{PROMO_FOOTER}",
        reply_markup=get_styles_keyboard(),
        parse_mode="HTML"
    )
    await status_msg.delete()
    await state.set_state(ImageState.waiting_for_style)

@router.callback_query(ImageState.waiting_for_color, F.data.startswith("color_"))
async def handle_preset_color(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    image_bytes = data.get("image_bytes")
    if not image_bytes:
        await callback.answer("Сначала отправь фото!", show_alert=True)
        return

    hex_color = callback.data.split("_")[1]
    await callback.answer("Рендерю...")
    status_msg = await callback.message.answer("⏳ Обработка...")

    result_bytes = await asyncio.to_thread(process_silhouette, image_bytes, hex_color)
    output_file = BufferedInputFile(result_bytes, filename=f"serialkill4_{hex_color}.jpg")
    
    await callback.message.answer_photo(
        photo=output_file,
        caption=f"Стиль: <b>SILHOUETTE (#{hex_color})</b>{PROMO_FOOTER}",
        reply_markup=get_styles_keyboard(),
        parse_mode="HTML"
    )
    await status_msg.delete()
    await state.set_state(ImageState.waiting_for_style)

@router.callback_query(ImageState.waiting_for_style, F.data.startswith("style_"))
async def handle_style_choice(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    image_bytes = data.get("image_bytes")
    
    if not image_bytes:
        await callback.answer("Сначала отправь фото!", show_alert=True)
        return

    style = callback.data.split("_")[1]
    await callback.answer("Рендерю...")
    status_msg = await callback.message.answer("⏳ Обработка...")

    if style == "xerox":
        result_bytes = await asyncio.to_thread(process_xerox, image_bytes)
    elif style == "glitch":
        result_bytes = await asyncio.to_thread(process_glitch, image_bytes)
    elif style == "thermal":
        result_bytes = await asyncio.to_thread(process_thermal, image_bytes)
    else:
        return

    output_file = BufferedInputFile(result_bytes, filename=f"serialkill4_{style}.jpg")
    await callback.message.answer_photo(
        photo=output_file,
        caption=f"Стиль: <b>{style.upper()}</b>{PROMO_FOOTER}",
        reply_markup=get_styles_keyboard(),
        parse_mode="HTML"
    )
    await status_msg.delete()
