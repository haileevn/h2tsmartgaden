"""SMTP provider. Without SMTP_HOST, delivery stays QUEUED for operator inspection."""

import json
import os
import smtplib
import time
from email.message import EmailMessage
from cryptography.fernet import Fernet
from sqlalchemy import select
from h2t.db import transaction
from h2t.models import MailOutbox

if not os.getenv("SMTP_HOST"):
    raise SystemExit("SMTP_HOST chưa cấu hình; email vẫn nằm trong outbox.")
while True:
    with transaction() as db:
        for item in db.scalars(
            select(MailOutbox)
            .where(MailOutbox.status == "QUEUED")
            .with_for_update(skip_locked=True)
            .limit(20)
        ):
            payload = json.loads(
                Fernet(os.environ["CREDENTIAL_KEY"].encode()).decrypt(
                    item.encrypted_payload.encode()
                )
            )
            msg = EmailMessage()
            msg["From"] = os.environ["SMTP_FROM"]
            msg["To"] = payload["email"]
            msg["Subject"] = "H2T Smart Garden · " + item.kind
            msg.set_content(
                "Mã xác nhận H2T của bạn có hiệu lực 30 phút.\n\n"
                + payload["token"]
                + "\n\nKhông chia sẻ mã này với người khác."
            )
            with smtplib.SMTP(
                os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587")), timeout=15
            ) as smtp:
                smtp.starttls()
                if os.getenv("SMTP_USER"):
                    smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
                smtp.send_message(msg)
            item.status = "SENT"
    time.sleep(5)
