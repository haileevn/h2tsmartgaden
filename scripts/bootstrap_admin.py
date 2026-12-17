"""Grant platform admin to an existing account using the migration role. No default password."""

import os
from sqlalchemy import select
from h2t.db import transaction
from h2t.models import User, PlatformRole

email = (
    os.environ.get("H2T_ADMIN_EMAIL")
    or input("Email tài khoản H2T đã đăng ký: ").strip()
)
with transaction() as db:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if not user:
        raise SystemExit("Chưa có tài khoản. Đăng ký trước rồi chạy lại.")
    if db.get(PlatformRole, user.id):
        raise SystemExit("Tài khoản đã có platform role.")
    db.add(PlatformRole(user_id=user.id, role="SUPER_ADMIN"))
print("Đã cấp SUPER_ADMIN. Không cấp quyền điều khiển van khách hàng.")
