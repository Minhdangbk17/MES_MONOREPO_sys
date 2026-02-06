#python backend/check_perm.py
# backend/check_perm.py
import asyncio
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.core.database import SessionLocal
from app.modules.users.models import User

async def check_admin_permissions():
    async with SessionLocal() as db:
        print("🔍 Đang kiểm tra quyền của user 'admin'...")
        
        # Load User kèm theo Roles và Permissions của Role đó
        query = (
            select(User)
            .where(User.username == "admin")
            .options(
                selectinload(User.roles).selectinload(Role.permissions)
            )
        )
        result = await db.execute(query)
        user = result.scalars().first()

        if not user:
            print("❌ Không tìm thấy user 'admin'")
            return

        print(f"👤 User: {user.username} (Superuser: {user.is_superuser})")
        print(f"🔑 Roles: {[r.name for r in user.roles]}")
        
        all_perms = set()
        for role in user.roles:
            print(f"   Role '{role.name}' có các quyền:")
            for p in role.permissions:
                print(f"     - {p.name} ({p.description})")
                all_perms.add(p.name)
        
        print("-" * 30)
        required = ["users:view", "users:create", "audit:view"]
        missing = [p for p in required if p not in all_perms]
        
        if missing:
            print(f"❌ THIẾU QUYỀN: {missing} -> Đây là nguyên nhân lỗi 403!")
        else:
            print("✅ Tài khoản CÓ ĐỦ QUYỀN trong Database.")
            print("👉 Nếu vẫn lỗi 403, nguyên nhân là do code API không load được quyền (Lazy Loading).")

if __name__ == "__main__":
    # Import Role model ở trong hàm để tránh lỗi vòng lặp nếu cần, 
    # nhưng ở đây import đầu file là ổn nếu cấu trúc project chuẩn.
    from app.modules.users.models import Role 
    asyncio.run(check_admin_permissions())