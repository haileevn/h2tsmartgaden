import time
from sqlalchemy import select
from .db import scope
from .models import (
    Approval,
    ApprovalTiming,
    Task,
    Notification,
    Command,
    Tenant,
)


def sweep(db, now=None):
    now = now or time.time()
    for tenant in db.scalars(select(Tenant)):
        scope(db, tenant.id)
        for approval in db.scalars(
            select(Approval).where(
                Approval.tenant_id == tenant.id,
                Approval.status.in_(("PENDING", "SNOOZED")),
            )
        ):
            if approval.expires < now:
                approval.status = "EXPIRED"
                continue
            timing = db.get(ApprovalTiming, approval.id)
            if timing and timing.remind_at <= now:
                if approval.status == "SNOOZED":
                    approval.status = "PENDING"
                if timing.reminders < 5:
                    db.add(
                        Notification(
                            tenant_id=tenant.id,
                            event_key=f"reminder:{approval.id}:{timing.reminders}",
                            message="Vẫn còn công việc chăm sóc cây cần xác nhận.",
                            created=now,
                        )
                    )
                    timing.reminders += 1
                    timing.remind_at = now + 1800
        for task in db.scalars(
            select(Task).where(
                Task.tenant_id == tenant.id,
                Task.status == "OPEN",
                Task.created < now - 3600,
            )
        ):
            task.status = "OVERDUE"
            db.add(
                Notification(
                    tenant_id=tenant.id,
                    event_key="overdue:" + task.id,
                    message="Công việc chăm sóc cây đã quá hạn. Hệ thống vẫn chờ xác nhận.",
                    severity="WARNING",
                    created=now,
                )
            )
        for command in db.scalars(
            select(Command).where(
                Command.tenant_id == tenant.id,
                Command.status.in_(("ACKNOWLEDGED", "EXECUTING")),
                Command.expires < now - 1800,
            )
        ):
            command.status = "TIMEOUT"
