# app/core/security.py
import asyncio
import functools
import uuid
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Union, Optional

from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.config import (
    SECRET_KEY, 
    REFRESH_SECRET_KEY, 
    ALGORITHM, 
    ACCESS_TOKEN_EXPIRE_MINUTES, 
    REFRESH_TOKEN_EXPIRE_DAYS
)
from app.core.database import get_db
from app.modules.users.models import User, Role
from app.modules.auth.models import RefreshToken

# --- Configuration ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

# --- 1. Password Utilities (Async Optimized) ---

def _verify_password_sync(plain_password: str, hashed_password: str) -> bool:
    """Hàm đồng bộ chạy passlib (CPU-bound)"""
    return pwd_context.verify(plain_password, hashed_password)

def _get_password_hash_sync(password: str) -> str:
    """Hàm đồng bộ chạy passlib (CPU-bound)"""
    return pwd_context.hash(password)

async def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Xác thực mật khẩu bất đồng bộ."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None, 
        functools.partial(_verify_password_sync, plain_password, hashed_password)
    )

async def get_password_hash(password: str) -> str:
    """Băm mật khẩu bất đồng bộ."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None, 
        functools.partial(_get_password_hash_sync, password)
    )

# --- 2. Token Utilities & Time Helpers ---

def generate_random_token_string(length: int = 32) -> str:
    """Tạo chuỗi ngẫu nhiên an toàn (URL-safe)."""
    return secrets.token_urlsafe(length)

def hash_token(token: str) -> str:
    """Băm token bằng SHA256 (nhanh & an toàn cho token ngẫu nhiên)."""
    return hashlib.sha256(token.encode()).hexdigest()

def verify_token(plain_token: str, hashed_token: str) -> bool:
    """Kiểm tra token thô có khớp với hash."""
    return hash_token(plain_token) == hashed_token

def get_utc_now_naive() -> datetime:
    """
    Trả về thời gian UTC hiện tại nhưng loại bỏ thông tin timezone (Offset-naive).
    Dùng cho cột TIMESTAMP WITHOUT TIME ZONE trong PostgreSQL.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)

def get_expiration_time_naive(days: int = 0, minutes: int = 0) -> datetime:
    """
    Tính toán thời gian hết hạn và trả về dạng Naive UTC.
    Hàm này QUAN TRỌNG để sửa lỗi 'can't subtract offset-naive'.
    """
    now_aware = datetime.now(timezone.utc)
    delta = timedelta(days=days, minutes=minutes)
    # Cộng delta trước rồi mới bỏ timezone
    return (now_aware + delta).replace(tzinfo=None)

def create_access_token(
    subject: Union[str, Any], 
    expires_delta: timedelta = None, 
    data: dict = None
) -> str:
    """Tạo JWT Access Token."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {"exp": expire, "sub": str(subject)}
    if data:
        to_encode.update(data)
    
    # JWT library tự xử lý việc convert datetime sang timestamp
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def create_refresh_token(
    db: AsyncSession, 
    subject: Union[str, Any], 
    family_id: Optional[uuid.UUID] = None
) -> str:
    """
    Hàm legacy hỗ trợ tạo JWT Refresh Token.
    Đã fix lỗi timezone cho hàm này luôn.
    """
    current_family_id = family_id or uuid.uuid4()
    # Logic tạo JWT
    expires_at_aware = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {
        "exp": expires_at_aware, 
        "sub": str(subject), 
        "type": "refresh",
        "family_id": str(current_family_id)
    }
    encoded_jwt = jwt.encode(to_encode, REFRESH_SECRET_KEY, algorithm=ALGORITHM)
    
    # Logic lưu DB (Sử dụng Naive Time)
    expires_at_naive = get_expiration_time_naive(days=REFRESH_TOKEN_EXPIRE_DAYS)
    
    token_db = RefreshToken(
        user_id=subject,
        token_hash=encoded_jwt, 
        status="active",
        family_id=current_family_id,
        expires_at=expires_at_naive # Fix: Naive datetime
    )
    db.add(token_db)
    return encoded_jwt

# --- 3. Auth Dependencies (CORE FIX HERE) ---

async def get_current_user(
    db: AsyncSession = Depends(get_db), 
    token: str = Depends(oauth2_scheme)
) -> User:
    """
    Lấy thông tin user hiện tại từ Token.
    QUAN TRỌNG: Sử dụng selectinload để nạp Roles và Permissions ngay lập tức.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Không thể xác thực thông tin đăng nhập",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        token_version_in_jwt: int = payload.get("version", 0)
        
        if user_id is None:
            raise credentials_exception
            
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token đã hết hạn",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError:
        raise credentials_exception

    # --- FIX: EAGER LOADING ---
    # Load User kèm theo Roles và Permissions của Role đó để tránh lỗi Lazy Loading (403 Forbidden)
    result = await db.execute(
        select(User)
        .options(
            selectinload(User.preferences),                  # Load cấu hình cá nhân
            selectinload(User.roles).selectinload(Role.permissions) # Load Roles -> Permissions
        )
        .where(User.id == user_id)
    )
    user = result.scalars().first()

    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tài khoản đã bị vô hiệu hóa."
        )
    
    if hasattr(user, "token_version") and token_version_in_jwt != user.token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập đã thay đổi, vui lòng đăng nhập lại."
        )

    return user

async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    return current_user

# --- 4. Permission Checker ---

class PermissionChecker:
    def __init__(self, required_permission: str):
        self.required_permission = required_permission

    async def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        """
        Dependency kiểm tra quyền hạn.
        Trả về: User object (nếu có quyền) để tiếp tục dùng trong API.
        """
        # Nếu user là Superuser, cho qua mọi quyền
        if user.is_superuser:
            return user

        if not user.roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tài khoản chưa được phân quyền."
            )
        
        # Tạo tập hợp các quyền duy nhất từ tất cả các Role của User
        # Lưu ý: perm.name phải khớp với DB (vd: 'users:view', 'audit:view')
        user_permissions = {
            perm.name 
            for role in user.roles 
            for perm in role.permissions
        }
        
        if self.required_permission not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Quyền truy cập bị từ chối. Cần quyền: {self.required_permission}"
            )
        
        # Quan trọng: Phải trả về User để Dependency Injection hoạt động đúng
        return user