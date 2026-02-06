# app/api/deps.py
from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

# --- 1. SỬA PHẦN IMPORT ---
# Import get_db từ Core Database
from app.core.database import get_db 
# Sử dụng get_current_user đã được tối ưu hóa bảo mật (Kill Switch, Token Version) từ Core Security
from app.core.security import get_current_user
# Import Models từ module Users (Nơi định nghĩa User, Role, Permission)
from app.modules.users import models

# Xóa bỏ các import liên quan đến UserRole (Enum) cũ để tránh khóa cứng hệ thống
#

# OAuth2PasswordBearer giúp tích hợp nút "Authorize" trên Swagger UI
reusable_oauth2 = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

# --- 2. CẬP NHẬT HÀM get_current_active_superuser ---
async def get_current_active_superuser(
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> models.User:
    """
    Dependency kiểm tra quyền quản trị tối cao.
    Thay vì kiểm tra tên Role, hàm này sẽ duyệt qua tất cả các quyền (Permissions) 
    trong tất cả các vai trò (Roles) mà User đang nắm giữ.
    """
    
    # --- FIX: Cập nhật user_id vào session.info cho Audit Log ---
    db.info["user_id"] = current_user.id

    # Định nghĩa "Siêu quyền hạn" (Thẻ bài miễn tử)
    ADMIN_PERMISSION = "sys:admin_access"
    
    # Biến cờ (flag) kiểm tra quyền
    is_superuser = False
    
    # --- Vòng lặp Duyệt danh sách Role (Quan hệ N-N) ---
    # User bây giờ có nhiều Role, ta phải lục soát tất cả
    for role in current_user.roles:
        
        # --- Vòng lặp Duyệt danh sách Permission của Role đó ---
        for perm in role.permissions:
            
            # Kiểm tra điều kiện quyền tối thượng
            if perm.name == ADMIN_PERMISSION:
                is_superuser = True
                break  # Thoát vòng lặp Permission ngay khi tìm thấy
        
        if is_superuser:
            break  # Thoát vòng lặp Role ngay khi đã xác nhận là Superuser
            
    # --- Quyết định cuối cùng ---
    # Nếu sau khi lục soát hết mà không thấy quyền 'sys:admin_access'
    if not is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản của bạn không có quyền 'Quản trị hệ thống'. Truy cập bị từ chối."
        )
        
    return current_user

# Dependency bổ sung: Lấy user đang hoạt động (Không cần check quyền Admin)
async def get_current_active_user(
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> models.User:
    """Trả về thông tin người dùng hiện tại nếu họ còn Active."""
    # --- FIX: Cập nhật user_id vào session.info cho Audit Log ---
    db.info["user_id"] = current_user.id
    return current_user