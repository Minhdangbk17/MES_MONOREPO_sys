# backend/force_reset.py
import asyncio
import uuid6
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import SessionLocal
from app.modules.users.models import User, Role, Permission

async def force_reset_admin_permissions():
    async with SessionLocal() as db:
        print("🛠️ Đang tiến hành FORCE RESET quyền Admin...")
        
        # 1. Định nghĩa danh sách quyền CHUẨN (Hardcode để đảm bảo không bị thiếu)
        required_permissions = [
            {"name": "users:view", "module": "users", "description": "Xem danh sách người dùng"},
            {"name": "users:create", "module": "users", "description": "Tạo người dùng mới"},
            {"name": "users:manage", "module": "users", "description": "Quản lý người dùng và phân quyền"},
            {"name": "audit:view", "module": "audit", "description": "Xem nhật ký hệ thống"},
            {"name": "sys:admin_access", "module": "system", "description": "Quản trị hệ thống"}
        ]

        # 2. Tìm hoặc Tạo các Permission trong DB
        db_perms = []
        for p_data in required_permissions:
            res = await db.execute(select(Permission).where(Permission.name == p_data["name"]))
            perm = res.scalars().first()
            if not perm:
                perm = Permission(id=uuid6.uuid7(), **p_data)
                db.add(perm)
                print(f"   + Tạo mới quyền thiếu: {p_data['name']}")
            db_perms.append(perm)
        
        await db.flush() # Đảm bảo permission có ID

        # 3. Lấy Role Admin
        res = await db.execute(
            select(Role).where(Role.name == "Admin").options(selectinload(Role.permissions))
        )
        admin_role = res.scalars().first()
        
        if not admin_role:
            print("❌ LỖI: Không tìm thấy Role 'Admin'. Hãy chạy seed.py trước.")
            return

        # 4. NUCLEAR OPTION: Xóa sạch và Gán lại
        print(f"   - Quyền hiện tại: {len(admin_role.permissions)}")
        
        # Xóa hết quyền cũ
        admin_role.permissions.clear()
        # await db.flush() # Flush lệnh xóa

        # Gán danh sách mới
        admin_role.permissions = db_perms
        
        # 5. Commit
        try:
            await db.commit()
            print("✅ Đã GÁN LẠI quyền thành công!")
            print(f"👉 Role Admin giờ có {len(db_perms)} quyền.")
        except Exception as e:
            await db.rollback()
            print(f"❌ Lỗi khi commit: {e}")

if __name__ == "__main__":
    asyncio.run(force_reset_admin_permissions())