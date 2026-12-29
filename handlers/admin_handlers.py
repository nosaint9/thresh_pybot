import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards.admin_inline import get_admin_keyboard, get_admin_cancel_keyboard
from database import (
    is_admin,
    activate_pro,
    revoke_pro,
    add_admin,
    remove_admin,
    get_stats,
    get_all_users,
)

import logging
logger = logging.getLogger(__name__)

router = Router()

class AdminState(StatesGroup):
    waiting_give_pro = State()
    waiting_take_pro = State()
    waiting_add_admin = State()
    waiting_del_admin = State()
    waiting_broadcast = State()

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer(
        "🛠 <b>ADMIN PANEL // THRRESHBOT</b>\n\nВыбери действие:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "adm_back")
async def admin_back(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    await state.clear()
    await callback.message.edit_text(
        "🛠 <b>ADMIN PANEL // THRRESHBOT</b>\n\nВыбери действие:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "adm_close")
async def admin_close(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    await state.clear()
    await callback.message.delete()
    await callback.answer()

@router.callback_query(F.data == "adm_stats")
async def admin_stats(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    total_users, pro_users, total_admins = await get_stats()
    await callback.message.edit_text(
        f"📊 <b>СТАТИСТИКА БОТА</b>\n\n"
        f"👤 Всего пользователей: <b>{total_users}</b>\n"
        f"💎 Активных PRO: <b>{pro_users}</b>\n"
        f"👑 Админов: <b>{total_admins}</b>",
        reply_markup=get_admin_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "adm_give_pro")
async def ask_give_pro(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    await state.set_state(AdminState.waiting_give_pro)
    await callback.message.edit_text(
        "➕ <b>ВЫДАЧА PRO</b>\n\n"
        "Отправь <code>user_id</code> и количество месяцев через пробел.\n"
        "Пример: <code>123456789 1</code>",
        reply_markup=get_admin_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminState.waiting_give_pro, F.text)
async def process_give_pro(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    parts = message.text.strip().split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        await message.answer(
            "❌ Неверный формат. Введи два числа через пробел (например: <code>123456789 1</code>):",
            reply_markup=get_admin_cancel_keyboard(),
            parse_mode="HTML"
        )
        return

    target_id = int(parts[0])
    months = int(parts[1])
    logger.info(f"Admin {message.from_user.id} gave PRO ({months}m) to {target_id}")
    await activate_pro(months, target_id)
    await state.clear()
    await message.answer(
        f"✅ Пользователю <code>{target_id}</code> выдана подписка PRO на <b>{months} мес.</b>",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "adm_take_pro")
async def ask_take_pro(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    await state.set_state(AdminState.waiting_take_pro)
    await callback.message.edit_text(
        "➖ <b>СНЯТИЕ PRO</b>\n\nОтправь <code>user_id</code> пользователя:",
        reply_markup=get_admin_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminState.waiting_take_pro, F.text)
async def process_take_pro(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    raw = message.text.strip()
    if not raw.isdigit():
        await message.answer(
            "❌ ID должен состоять только из цифр:",
            reply_markup=get_admin_cancel_keyboard()
        )
        return

    target_id = int(raw)
    logger.info(f"Admin {message.from_user.id} revoked PRO from {target_id}")
    await revoke_pro(target_id)
    await state.clear()
    await message.answer(
        f"✅ У пользователя <code>{target_id}</code> отозвана подписка PRO.",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "adm_add_admin")
async def ask_add_admin(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    await state.set_state(AdminState.waiting_add_admin)
    await callback.message.edit_text(
        "👑 <b>НАЗНАЧЕНИЕ АДМИНА</b>\n\nОтправь <code>user_id</code> нового администратора:",
        reply_markup=get_admin_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminState.waiting_add_admin, F.text)
async def process_add_admin(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    raw = message.text.strip()
    if not raw.isdigit():
        await message.answer(
            "❌ ID должен состоять только из цифр:",
            reply_markup=get_admin_cancel_keyboard()
        )
        return

    target_id = int(raw)
    logger.info(f"Admin {message.from_user.id} added new admin {target_id}")
    await add_admin(target_id)
    await state.clear()
    await message.answer(
        f"✅ Пользователь <code>{target_id}</code> назначен администратором.",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "adm_del_admin")
async def ask_del_admin(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    await state.set_state(AdminState.waiting_del_admin)
    await callback.message.edit_text(
        "🚫 <b>СНЯТИЕ АДМИНА</b>\n\nОтправь <code>user_id</code> администратора:",
        reply_markup=get_admin_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminState.waiting_del_admin, F.text)
async def process_del_admin(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    raw = message.text.strip()
    if not raw.isdigit():
        await message.answer(
            "❌ ID должен состоять только из цифр:",
            reply_markup=get_admin_cancel_keyboard()
        )
        return

    target_id = int(raw)
    logger.info(f"Admin {message.from_user.id} removed admin {target_id}")
    removed = await remove_admin(target_id)
    await state.clear()
    if removed:
        await message.answer(
            f"✅ Пользователь <code>{target_id}</code> удалён из списка админов.",
            reply_markup=get_admin_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "❌ Нельзя снять права с главного владельца бота.",
            reply_markup=get_admin_keyboard()
        )

@router.callback_query(F.data == "adm_broadcast")
async def ask_broadcast(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer()
        return
    await state.set_state(AdminState.waiting_broadcast)
    await callback.message.edit_text(
        "📢 <b>РАССЫЛКА</b>\n\n"
        "Отправь сообщение (текст, фото или пост), которое нужно разослать всем пользователям бота:",
        reply_markup=get_admin_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminState.waiting_broadcast)
async def process_broadcast(message: Message, state: FSMContext, bot: Bot):
    if not await is_admin(message.from_user.id):
        return
    await state.clear()
    users = await get_all_users()
    status_msg = await message.answer(f"⏳ Начинаю рассылку по {len(users)} пользователям...")

    sent = 0
    failed = 0
    for uid in users:
        try:
            await message.copy_to(chat_id=uid)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)

    logger.info(f"Admin {message.from_user.id} finished broadcast: sent={sent}, failed={failed}")
    await status_msg.delete()
    await message.answer(
        f"✅ <b>Рассылка завершена</b>\n\n"
        f"Доставлено: <b>{sent}</b>\n"
        f"Не доставлено (заблокировали бота): <b>{failed}</b>",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )

