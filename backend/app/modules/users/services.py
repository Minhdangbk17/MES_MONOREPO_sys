# app/modules/users/services.py
from typing import Optional, List, Any
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select, update, or_, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.base_service import BaseService
from .models import User, UserPreference, Role, role_permissions, Permission
from .schemas import UserCreate, UserUpdate, UserPreferenceUpdate 

class UserService(BaseService[User, UserCreate, UserUpdate]):
    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def create_user_with_roles(self, user_in: UserCreate) -> User:
        # 1. Kiểm tra username/email đã tồn tại chưa
        query = select(User).where(
            (User.username == user_in.username) | (User.email == user_in.email)
        )
        existing_user = await self.db.execute(query)
        if existing_user.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username hoặc Email đã được sử dụng."
            )

        # 2. Xử lý Roles (Many-to-Many)
        db_roles = []
        if user_in.role_ids:
            roles_query = select(Role).where(Role.id.in_(user_in.role_ids))
            roles_result = await self.db.execute(roles_query)
            db_roles = roles_result.scalars().all()
            
            if len(db_roles) != len(user_in.role_ids):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Một hoặc nhiều Role ID không tồn tại."
                )

        # 3. Hash mật khẩu
        hashed_password = await security.get_password_hash(user_in.password)

        # 4. Tạo User Object
        db_user = User(
            username=user_in.username,
            email=user_in.email,
            full_name=user_in.full_name,
            hashed_password=hashed_password,
            is_active=user_in.is_active,
            roles=db_roles 
        )

        # 5. Tạo UserPreference mặc định (1-1 relationship)
        db_user.preferences = UserPreference(user=db_user)

        self.db.add(db_user)
        try:
            await self.db.commit()
            await self.db.refresh(db_user)
        except Exception as e:
            await self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail=f"Lỗi khi tạo người dùng: {str(e)}"
            )
            
        return db_user

    async def update_user_roles(self, user_id: UUID, user_update: UserUpdate) -> User:
        # Lấy user kèm theo roles cũ
        query = select(User).options(selectinload(User.roles)).where(User.id == user_id)
        result = await self.db.execute(query)
        db_user = result.scalars().first()
        
        if not db_user:
            raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")

        update_data = user_update.model_dump(exclude_unset=True)
        
        if "password" in update_data:
            hashed = await security.get_password_hash(update_data.pop("password"))
            db_user.hashed_password = hashed
        
        if "role_ids" in update_data:
            role_ids = update_data.pop("role_ids")
            if role_ids is not None:
                roles_result = await self.db.execute(
                    select(Role).where(Role.id.in_(role_ids))
                )
                new_roles = roles_result.scalars().all()
                if len(new_roles) != len(role_ids):
                    raise HTTPException(status_code=400, detail="Danh sách Role IDs không hợp lệ.")
                db_user.roles = new_roles

        for key, value in update_data.items():
            setattr(db_user, key, value)

        try:
            self.db.add(db_user)
            await self.db.commit()
            await self.db.refresh(db_user)
        except Exception as e:
            await self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Lỗi cập nhật: {str(e)}")
            
        return db_user

    # --- BỔ SUNG: LẤY DANH SÁCH ROLE ---
    async def get_all_roles(self) -> List[Role]:
        """
        Lấy danh sách tất cả các vai trò (Roles) trong hệ thống.
        Sắp xếp theo tên để dễ hiển thị.
        """
        query = select(Role).options(selectinload(Role.permissions)).order_by(Role.name)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def toggle_user_status(self, user_id: UUID) -> dict:
        """Khóa hoặc Mở khóa tài khoản người dùng."""
        user = await self.db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
        
        user.is_active = not user.is_active
        
        # --- NEW: Nếu khóa tài khoản, thu hồi tất cả Refresh Token ---
        if not user.is_active:
            from app.modules.auth.models import RefreshToken
            # Import update statement
            stmt = (
                update(RefreshToken)
                .where(RefreshToken.user_id == user_id)
                .values(status="revoked")
            )
            await self.db.execute(stmt)
            
        await self.db.commit()
        return {"id": user.id, "username": user.username, "is_active": user.is_active}

    # --- CÁC HÀM KHÁC ---
    
    async def get_all_permissions(self):
        result = await self.db.execute(select(Permission).order_by(Permission.module))
        return result.scalars().all()

    async def update_role_permissions(self, role_id: UUID, permission_ids: List[UUID]):
        from sqlalchemy import delete
        
        role = await self.db.get(Role, role_id)
        if not role:
            raise HTTPException(status_code=404, detail="Không tìm thấy vai trò")

        await self.db.execute(
            delete(role_permissions).where(role_permissions.c.role_id == role_id)
        )

        if permission_ids:
            perm_result = await self.db.execute(
                select(Permission.id).where(Permission.id.in_(permission_ids))
            )
            valid_ids = perm_result.scalars().all()
            if len(valid_ids) != len(permission_ids):
                raise HTTPException(status_code=400, detail="Permission ID không hợp lệ")

            new_perms = [{"role_id": role_id, "permission_id": pid} for pid in valid_ids]
            await self.db.execute(role_permissions.insert(), new_perms)

        await self.db.commit()
        return {"status": "success", "message": f"Đã cập nhật quyền cho {role.name}"}

    async def get_users_with_roles(
        self, 
        search: str = None, 
        skip: int = 0, 
        limit: int = 100,
        sort_by: str = "created_at",
        sort_desc: bool = True
    ) -> dict:
        """
        Lấy danh sách Users kèm theo Roles, hỗ trợ Search, Sort và Pagination.
        Trả về dict: { items: List[User], total: int }
        """
        # 1. Query cơ bản
        query = select(User).options(selectinload(User.roles))
        
        # Query đếm tổng số bản ghi (dùng riêng để đếm chính xác khi có filter)
        count_query = select(func.count()).select_from(User)

        # 2. Áp dụng Filter (cho cả Query data và Query count)
        if search:
            search_term = f"%{search}%"
            filters = or_(
                User.username.ilike(search_term),
                User.email.ilike(search_term),
                User.full_name.ilike(search_term)
            )
            query = query.where(filters)
            count_query = count_query.where(filters)
            
        # 3. Tính tổng số bản ghi (Total)
        total = await self.db.scalar(count_query) or 0

        # 4. Áp dụng Sorting
        # Whitelist các trường được phép sort để tránh lỗi attribute hoặc injection
        valid_sort_fields = ["username", "email", "full_name", "created_at", "is_active"]
        if sort_by not in valid_sort_fields:
            sort_by = "created_at" # Fallback mặc định
            
        sort_column = getattr(User, sort_by)
        if sort_desc:
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # 5. Áp dụng Pagination
        query = query.offset(skip).limit(limit)
        
        # 6. Execute Query
        result = await self.db.execute(query)
        items = result.scalars().all()

        return {"items": items, "total": total}

    async def update_preferences(self, user_id: UUID, pref_in: UserPreferenceUpdate):
        stmt = (
            update(UserPreference)
            .where(UserPreference.user_id == user_id)
            .values(**pref_in.model_dump(exclude_unset=True))
        )
        await self.db.execute(stmt)
        await self.db.commit()

    async def get_audit_logs(self, user_id: UUID, skip: int = 0, limit: int = 20, start_date=None, end_date=None):
        from .models import AuditLog
        query = select(AuditLog).where(AuditLog.user_id == user_id).order_by(AuditLog.created_at.desc())
        
        if start_date:
            query = query.where(AuditLog.created_at >= start_date)
        if end_date:
            query = query.where(AuditLog.created_at <= end_date)
            
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()