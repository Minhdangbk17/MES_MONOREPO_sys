# backend/seed.py
import asyncio
import uuid6
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import SessionLocal
from app.modules.users.models import User, Role, Permission, UserPreference
from app.core.security import get_password_hash

async def seed_data():
    async with SessionLocal() as db:
        print("🚀 Đang khởi tạo dữ liệu Super Admin...")
        
        # 1. DANH SÁCH TẤT CẢ QUYỀN HẠN TRONG HỆ THỐNG
        # Cập nhật danh sách này khi bạn thêm chức năng mới
        permissions_to_seed = [
            # Module Users
            {"name": "users:view", "module": "users", "description": "Xem danh sách người dùng"},
            {"name": "users:create", "module": "users", "description": "Tạo người dùng mới"},
            {"name": "users:manage", "module": "users", "description": "Sửa/Xóa và phân quyền người dùng"},
            
            # Module Audit Logs
            {"name": "audit:view", "module": "audit", "description": "Xem nhật ký hệ thống (Audit Log)"},
            
            # Module System (Dự phòng)
            {"name": "sys:admin_access", "module": "system", "description": "Quyền quản trị cấp cao nhất"}
        ]
        
        # Lưu các object Permission thực tế từ DB vào list này
        all_db_permissions = []
        
        print(f"📦 Đang kiểm tra {len(permissions_to_seed)} quyền hạn...")
        
        for p_data in permissions_to_seed:
            # Kiểm tra xem quyền đã tồn tại chưa
            result = await db.execute(select(Permission).where(Permission.name == p_data["name"]))
            perm = result.scalars().first()
            
            if not perm:
                # Nếu chưa có thì tạo mới
                perm = Permission(id=uuid6.uuid7(), **p_data)
                db.add(perm)
                print(f"   + Đã tạo mới quyền: {p_data['name']}")
            
            all_db_permissions.append(perm)
        
        # Flush để đảm bảo các quyền mới tạo đã có ID (nếu cần dùng ngay)
        await db.flush()

        # 2. XỬ LÝ ROLE ADMIN (SUPER ADMIN)
        # Load Role Admin kèm theo danh sách permissions hiện tại
        result = await db.execute(
            select(Role).where(Role.name == "Admin").options(selectinload(Role.permissions))
        )
        admin_role = result.scalars().first()
        
        if not admin_role:
            admin_role = Role(
                id=uuid6.uuid7(),
                name="Admin",
                description="Quản trị viên toàn quyền (Super Admin)"
            )
            db.add(admin_role)
            print("👤 Đã tạo mới Role: Admin")
        
        # --- QUAN TRỌNG: GÁN TẤT CẢ QUYỀN CHO ROLE ADMIN ---
        # Ghi đè danh sách quyền của Role Admin bằng danh sách đầy đủ vừa lấy ở bước 1
        admin_role.permissions = all_db_permissions
        print("🔓 Đã cập nhật FULL quyền cho Role Admin.")

        # 3. XỬ LÝ USER ADMIN
        # Load User Admin kèm theo Roles
        user_result = await db.execute(
            select(User)
            .where(User.username == "admin")
            .options(selectinload(User.roles))
        )
        admin_user = user_result.scalars().first()
        
        if not admin_user:
            hashed_pw = await get_password_hash("admin123")
            admin_user = User(
                id=uuid6.uuid7(),
                username="admin",
                email="admin@mes.com",
                full_name="Super Administrator",
                hashed_password=hashed_pw,
                is_active=True,
                is_superuser=True, # Cờ này dùng để bypass ở một số logic đặc biệt nếu cần
                roles=[admin_role]
            )
            # Tạo preferences mặc định
            admin_user.preferences = UserPreference(user=admin_user)
            db.add(admin_user)
            print("🔑 Đã tạo tài khoản: admin")
        else:
            # Nếu user đã tồn tại, kiểm tra xem đã có role Admin chưa
            has_admin_role = False
            for r in admin_user.roles:
                if r.name == "Admin":
                    has_admin_role = True
                    break
            
            if not has_admin_role:
                admin_user.roles.append(admin_role)
                print("✅ Đã gán thêm Role Admin cho tài khoản 'admin' cũ.")

        # 4. COMMIT THAY ĐỔI
        try:
            await db.commit()
            print("\n" + "="*40)
            print("✅ KHỞI TẠO THÀNH CÔNG!")
            print(f"👉 Tài khoản: admin")
            print(f"👉 Mật khẩu:  admin123")
            print(f"👉 Quyền hạn: {len(all_db_permissions)} quyền (Users, Audit, System...)")
            print("="*40)
        except Exception as e:
            await db.rollback()
            print(f"❌ Lỗi khi lưu dữ liệu: {str(e)}")

if __name__ == "__main__":
    asyncio.run(seed_data())