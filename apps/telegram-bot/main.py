"""Optional bot. Starting it requires an operator-supplied Telegram token."""

import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from fastapi import HTTPException
from sqlalchemy import select
from h2t.db import transaction, scope
from h2t.models import TelegramAccount, Member, Tenant, Device, Approval, Task
from h2t.telegram import link_account, telegram_context, approval_context
from h2t.main import approve

bot = Bot(os.environ["TELEGRAM_BOT_TOKEN"])
dp = Dispatcher()


@dp.message(Command("start", "help"))
async def start(message: Message):
    await message.answer(
        "H2T Smart Garden Bot\n/link <mã một lần từ website>\n/houses · /status · /pending · /tasks\nMọi thao tác đều kiểm tra quyền tenant hiện tại."
    )


@dp.message(Command("link"))
async def link(message: Message):
    try:
        raw = message.text.split(maxsplit=1)[1]
        link_account(message.from_user.id, raw)
        await message.answer("Đã liên kết tài khoản H2T.")
    except (IndexError, HTTPException) as error:
        await message.answer(getattr(error, "detail", "Dùng /link <mã từ website>"))


@dp.message(Command("houses", "status", "pending", "tasks"))
async def status(message: Message):
    with transaction() as db:
        account = db.get(TelegramAccount, str(message.from_user.id))
        if not account:
            await message.answer("Cần liên kết tài khoản bằng /link.")
            return
        memberships = list(
            db.scalars(select(Member).where(Member.user_id == account.user_id))
        )
        for member in memberships:
            ctx = telegram_context(message.from_user.id, member.tenant_id)
            scope(db, ctx[0])
            tenant = db.get(Tenant, ctx[0])
            if message.text.startswith("/pending"):
                items = list(
                    db.scalars(
                        select(Approval).where(
                            Approval.tenant_id == ctx[0], Approval.status == "PENDING"
                        )
                    )
                )
                for approval in items:
                    keyboard = InlineKeyboardMarkup(
                        inline_keyboard=[
                            [
                                InlineKeyboardButton(
                                    text="Đồng ý tưới",
                                    callback_data="approve:" + approval.id,
                                )
                            ]
                        ]
                    )
                    await message.answer(
                        f"H2T SMART GARDEN · {tenant.name}\nYêu cầu tưới {approval.id}",
                        reply_markup=keyboard,
                    )
                if not items:
                    await message.answer(f"{tenant.name}\nKhông có yêu cầu đang chờ.")
            else:
                devices = list(
                    db.scalars(select(Device).where(Device.tenant_id == ctx[0]))
                )
                tasks = list(
                    db.scalars(
                        select(Task).where(
                            Task.tenant_id == ctx[0], Task.status != "RESOLVED"
                        )
                    )
                )
                await message.answer(
                    f"H2T SMART GARDEN · {tenant.name}\n{len(devices)} thiết bị · {len(tasks)} việc chưa hoàn tất\n"
                    + "\n".join(
                        f"{d.code}: {d.moisture if d.moisture is not None else '—'}% · {d.mode}"
                        for d in devices
                    )
                )


@dp.callback_query(F.data.startswith("approve:"))
async def approval_callback(callback: CallbackQuery):
    try:
        id = callback.data.split(":", 1)[1]
        ctx = approval_context(callback.from_user.id, id)
        result = approve(id, ctx)
        await callback.answer("Đã gửi yêu cầu. Chờ thiết bị ACK.")
        await callback.message.edit_text(
            f"H2T Smart Garden\nLệnh {result['id']}\n{result['status']} · Chưa xác nhận tưới hoàn tất."
        )
    except HTTPException as error:
        await callback.answer(error.detail, show_alert=True)


if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
