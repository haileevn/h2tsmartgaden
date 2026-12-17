import time
from sqlalchemy import select
from fastapi import HTTPException
from .db import transaction, scope
from .models import TelegramAccount, TelegramLink, Member, Approval
from .security import digest


def link_account(telegram_id, raw):
    with transaction() as db:
        link = db.scalar(
            select(TelegramLink)
            .where(TelegramLink.token_hash == digest(raw))
            .with_for_update()
        )
        if not link or link.used or link.expires < time.time():
            raise HTTPException(403, "Mã liên kết không hợp lệ")
        existing = db.get(TelegramAccount, str(telegram_id))
        if existing and existing.user_id != link.user_id:
            raise HTTPException(409, "Telegram đã liên kết với tài khoản khác")
        if not existing:
            db.add(TelegramAccount(telegram_id=str(telegram_id), user_id=link.user_id))
        link.used = True


def telegram_context(telegram_id, tenant_id, write=False):
    with transaction() as db:
        account = db.get(TelegramAccount, str(telegram_id))
        if not account:
            raise HTTPException(403, "Cần liên kết tài khoản H2T")
        member = db.get(Member, (tenant_id, account.user_id))
        if not member or (write and member.role not in ("OWNER", "ADMIN", "OPERATOR")):
            raise HTTPException(403, "Không có quyền tại tenant này")
        return (tenant_id, account.user_id, member.role)


def approval_context(telegram_id, approval_id):
    # Never infer permission from callback payload alone. Check each current membership.
    with transaction() as db:
        account = db.get(TelegramAccount, str(telegram_id))
        if not account:
            raise HTTPException(403, "Cần liên kết tài khoản")
        for member in db.scalars(
            select(Member).where(Member.user_id == account.user_id)
        ):
            scope(db, member.tenant_id)
            approval = db.scalar(
                select(Approval).where(
                    Approval.id == approval_id, Approval.tenant_id == member.tenant_id
                )
            )
            if approval:
                return telegram_context(telegram_id, member.tenant_id, True)
    raise HTTPException(404, "Không tìm thấy yêu cầu được cấp quyền")
