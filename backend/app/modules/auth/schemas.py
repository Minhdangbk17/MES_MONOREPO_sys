import uuid
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, ConfigDict, Field, field_validator
from .models import UserRole # Import cùng thư mục

# --- 1. TOKEN SCHEMAS ---
class TokenSchema(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    type: Optional[str] = None # "access" hoặc "refresh"
    exp: Optional[int] = None

# --- 2. USER PREFERENCE SCHEMAS (CÁ NHÂN HÓA) ---
class UserPreferenceBase(BaseModel):
    theme: str = "light"
    language: str = "vi"
    sidebar_collapsed: bool = False

class UserPreferenceUpdate(BaseModel):
    theme: Optional[str] = None
    language: Optional[str] = None
    sidebar_collapsed: Optional[bool] = None

class UserPreferenceRead(UserPreferenceBase):
    model_config = ConfigDict(from_attributes=True)

# --- 3. AUDIT LOG SCHEMAS (TRUY VẾT) ---
class AuditLogRead(BaseModel):
    id: uuid.UUID
    action: str
    target_table: Optional[str] = None
    target_id: Optional[str] = None
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    ip_address: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# --- 4. USER SCHEMAS (QUẢN LÝ NGƯỜI DÙNG) ---

class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="Tên đăng nhập duy nhất")
    full_name: Optional[str] = Field(None, max_length=100)
    role: UserRole = UserRole.WORKER
    is_active: bool = True

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, description="Mật khẩu tối thiểu 8 ký tự")

    @field_validator('password')
    @classmethod
    def password_complexity(cls, v: str):
        if len(v) < 8:
            raise ValueError('Mật khẩu phải có ít nhất 8 ký tự')
        return v

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8)
    is_active: Optional[bool] = None
    role: Optional[UserRole] = None

class UserResponse(UserBase):
    id: uuid.UUID
    created_at: datetime
    # Tự động trả về kèm theo tùy chỉnh cá nhân nếu có
    preferences: Optional[UserPreferenceRead] = None 

    model_config = ConfigDict(from_attributes=True)

class UserWithLogs(UserResponse):
    # Dùng cho API xem chi tiết người dùng kèm lịch sử thao tác
    logs: List[AuditLogRead] = []