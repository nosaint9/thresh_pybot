import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards.inline import get_styles_keyboard
from services.image_processor import (
    process_xerox,
    process_red_silhouette,
    process_glitch,
)

router = Router()


class ImageState(StatesGroup):
    waiting_for_style = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🩸 **SERIALKILL4 COVER LAB**\n\n"
        "Кидай любую фотку — превращу её в обложку или визуал.",
        parse_mode="Markdown"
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
    elif style == "red":
        result_bytes = await asyncio.to_thread(process_red_silhouette, image_bytes)
    elif style == "glitch":
        result_bytes = await asyncio.to_thread(process_glitch, image_bytes)
    else:
        return

    output_file = BufferedInputFile(result_bytes, filename=f"{style}_cover.jpg")
    await callback.message.answer_photo(
        photo=output_file,
        caption=f"Стиль: **{style.upper()}** // Можешь выбрать другой эффект ниже 👇",
        reply_markup=get_styles_keyboard(),
        parse_mode="Markdown"
    )
    await status_msg.delete()
