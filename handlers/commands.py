import asyncio

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

router = Router()

from database import (
    new_user,
    drop_users,
    check_pro,
    activate_pro
)

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await new_user(message.from_user.id)
    
    await state.clear()
    await message.answer(
        "🩸 <b>SERIALKILL4 // VISUAL LAB</b>\n\n"
        "Кидай любую фотку — превращу её в обложку или арт.",
        parse_mode="HTML"
    )

@router.message(Command("drop"))
async def dropusers(message: Message):
    await drop_users()

    await message.answer("дропнул")

@router.message(Command("pro"))
async def checkpro(message: Message):
    exists = await check_pro(message.from_user.id)

    await message.answer(str(exists))


@router.message(Command("123"))
async def handl(message: Message):
    await activate_pro(2, message.from_user.id)