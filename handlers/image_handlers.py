import asyncio
import logging
import re
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, BufferedInputFile, LabeledPrice, PreCheckoutQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards.inline import get_styles_keyboard, get_colors_keyboard, get_pro_keyboard
from services.image_processor import (
    process_xerox,
    process_silhouette,
    process_glitch,
    process_thermal,
    process_pixel_sort,
    process_chrome,
    process_vhs,
)
from database import new_user, activate_pro, check_pro

logger = logging.getLogger(__name__)

PRO_PRICE_1M = 1
CURRENCY = "XTR"
PRO_STYLES = {"pixelsort", "chrome", "vhs"}

router = Router()

PROMO_FOOTER = "\n\n👁 Сделано в @rrthresh_bot // ТГК: ---"

class ImageState(StatesGroup):
    waiting_for_style = State()
    waiting_for_color = State()
    waiting_for_custom_hex = State()

async def _send_rendered_result(target_message: Message, result_bytes: bytes, style_label: str, filename_prefix: str, is_pro: bool):
    ext = "png" if is_pro else "jpg"
    output_file = BufferedInputFile(result_bytes, filename=f"{filename_prefix}.{ext}")
    caption = f"Стиль: <b>{style_label}</b>{PROMO_FOOTER}"

    await target_message.answer_photo(
        photo=output_file,
        caption=caption,
        reply_markup=get_styles_keyboard(is_pro),
        parse_mode="HTML"
    )
    if is_pro:
        doc_file = BufferedInputFile(result_bytes, filename=f"{filename_prefix}_HD.png")
        await target_message.answer_document(
            document=doc_file,
            caption="💎 Оригинал без сжатия (PRO)"
        )

@router.message(F.photo)
async def handle_photo(message: Message, state: FSMContext, bot: Bot):
    await new_user(message.from_user.id)
    photo = message.photo[-1]
    file = await bot.get_file(photo.file_id)
    file_io = await bot.download_file(file.file_path)
    
    await state.update_data(image_bytes=file_io.read())
    await state.set_state(ImageState.waiting_for_style)
    
    is_pro = await check_pro(message.from_user.id)
    await message.answer(
        "Выбери стиль обработки:",
        reply_markup=get_styles_keyboard(is_pro)
    )

@router.callback_query(F.data == "pro_info")
async def show_pro_info(callback: CallbackQuery):
    is_pro = await check_pro(callback.from_user.id)
    status_line = "✅ <b>У тебя уже активна подписка PRO!</b>\n\n" if is_pro else ""
    pro_text = (
        f"💎 <b>THRRESHBOT PRO</b>\n\n"
        f"{status_line}"
        "Что открывает подписка:\n"
        "• Генерация без стикера в углу\n"
        "• Экспорт в максимальном качестве без сжатия (PNG файлом)\n"
        "• Эксклюзивные пресеты (Pixel Sort, Chrome, VHS 90s)"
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
    await callback.answer()
    prices = [LabeledPrice(label="Доступ к PRO функциям", amount=PRO_PRICE_1M)]

    await callback.message.answer_invoice(
        title="PRO подписка на 1 месяц",
        description="Снимает ограничения и открывает доступ ко всем функциям бота.",
        provider_token="",
        payload="sub_pro_1m",
        currency=CURRENCY,
        prices=prices,
    )

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)

@router.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    payment_info = message.successful_payment

    if payment_info.invoice_payload == "sub_pro_1m":
        if payment_info.total_amount == PRO_PRICE_1M and payment_info.currency == CURRENCY:
            await activate_pro(1, message.from_user.id)
            logger.info(
                f"PRO purchased: user_id={message.from_user.id}, "
                f"amount={payment_info.total_amount} {payment_info.currency}, "
                f"charge_id={payment_info.telegram_payment_charge_id}"
            )
            await message.answer(
                "💎 <b>Оплата прошла успешно!</b>\n"
                "Статус PRO активирован: теперь доступны эксклюзивные фильтры, рендер без вотермарки и выгрузка в PNG.",
                reply_markup=get_styles_keyboard(True),
                parse_mode="HTML"
            )
@router.callback_query(F.data == "back_to_styles")
async def back_to_styles(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ImageState.waiting_for_style)
    is_pro = await check_pro(callback.from_user.id)
    if callback.message.photo:
        await callback.message.edit_caption(
            caption="Выбери стиль обработки:",
            reply_markup=get_styles_keyboard(is_pro)
        )
    else:
        await callback.message.edit_text(
            "Выбери стиль обработки:",
            reply_markup=get_styles_keyboard(is_pro)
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

    is_pro = await check_pro(message.from_user.id)
    status_msg = await message.answer("⏳ Обработка...")
    logger.info(f"Render: user_id={message.from_user.id}, style=silhouette_custom_{raw_hex}, is_pro={is_pro}")
    result_bytes = await asyncio.to_thread(process_silhouette, image_bytes, raw_hex, is_pro)
    
    await _send_rendered_result(
        target_message=message,
        result_bytes=result_bytes,
        style_label=f"SILHOUETTE (#{raw_hex.upper()})",
        filename_prefix=f"thrresh_{raw_hex}",
        is_pro=is_pro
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
    is_pro = await check_pro(callback.from_user.id)
    await callback.answer("Рендерю...")
    status_msg = await callback.message.answer("⏳ Обработка...")
    logger.info(f"Render: user_id={callback.from_user.id}, style=silhouette_{hex_color}, is_pro={is_pro}")

    result_bytes = await asyncio.to_thread(process_silhouette, image_bytes, hex_color, is_pro)
    await _send_rendered_result(
        target_message=callback.message,
        result_bytes=result_bytes,
        style_label=f"SILHOUETTE (#{hex_color})",
        filename_prefix=f"thrresh_{hex_color}",
        is_pro=is_pro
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
    is_pro = await check_pro(callback.from_user.id)

    if style in PRO_STYLES and not is_pro:
        await callback.answer("🔒 Этот эффект доступен только в PRO версии!", show_alert=True)
        return

    await callback.answer("Рендерю...")
    status_msg = await callback.message.answer("⏳ Обработка...")
    logger.info(f"Render: user_id={callback.from_user.id}, style={style}, is_pro={is_pro}")

    if style == "xerox":
        result_bytes = await asyncio.to_thread(process_xerox, image_bytes, is_pro)
    elif style == "glitch":
        result_bytes = await asyncio.to_thread(process_glitch, image_bytes, is_pro)
    elif style == "thermal":
        result_bytes = await asyncio.to_thread(process_thermal, image_bytes, is_pro)
    elif style == "pixelsort":
        result_bytes = await asyncio.to_thread(process_pixel_sort, image_bytes, is_pro)
    elif style == "chrome":
        result_bytes = await asyncio.to_thread(process_chrome, image_bytes, is_pro)
    elif style == "vhs":
        result_bytes = await asyncio.to_thread(process_vhs, image_bytes, is_pro)
    else:
        await status_msg.delete()
        return

    await _send_rendered_result(
        target_message=callback.message,
        result_bytes=result_bytes,
        style_label=style.upper(),
        filename_prefix=f"thrresh_{style}",
        is_pro=is_pro
    )
    await status_msg.delete()
