# app/modules/users/schemas.py
from pydantic import BaseModel, ConfigDict, Field, EmailStr
from uuid import UUID
from datetime import datetime
from typing import Optional, List, Any

# --- 1. TOKEN SCHEMAS ---
class TokenSchema(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    type: Optional[str] = None
    exp: Optional[int] = None
    version: Optional[int] = 0
    family_id: Optional[str] = None

# --- 2. USER PREFERENCES SCHEMAS ---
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

# --- 3. ROLE SCHEMAS ---
class PermissionRead(BaseModel):
    """
    Schema trả về thông tin chi tiết của từng quyền hạn.
    """
    id: UUID
    name: str
    module: str
    description: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class RoleRead(BaseModel):
    """
    Schema trả về thông tin vai trò, bao gồm danh sách các quyền đính kèm.
    """
    id: UUID
    name: str
    description: Optional[str] = None
    # Bổ sung danh sách permissions để Frontend áp dụng Ma trận phân quyền
    permissions: List[PermissionRead] = [] 

    model_config = ConfigDict(from_attributes=True)

class RolePermissionsUpdate(BaseModel):
    """
    Schema dùng để cập nhật danh sách quyền cho một vai trò.
    Việc bọc permission_ids trong object giúp API nhận JSON chuẩn: {"permission_ids": [...]}
    thay vì nhận một raw list dễ gây lỗi validate.
    """
    permission_ids: List[UUID]

# --- 4. AUDIT LOG SCHEMAS ---
class AuditLogRead(BaseModel):
    id: UUID
    created_at: datetime
    action: str
    table_name: Optional[str] = None
    record_id: Optional[str] = None
    old_values: Optional[Any] = None
    new_values: Optional[Any] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    request_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

# --- 5. USER MANAGEMENT SCHEMAS ---
class UserBase(BaseModel):
    """
    Đã loại bỏ trường role (Enum) cũ để chuyển sang quan hệ Many-to-Many.
    """
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    is_active: bool = True

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    role_ids: List[UUID] = Field(
        default_factory=list, 
        description="Danh sách ID của các vai trò gán cho người dùng"
    )

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=6)
    role_ids: Optional[List[UUID]] = None

class UserRead(UserBase):
    id: UUID
    is_superuser: bool = False
    created_at: datetime
    # Trả về danh sách Roles (Many-to-Many), lúc này mỗi Role đã có sẵn permissions bên trong
    roles: List[RoleRead] = []
    preferences: Optional[UserPreferenceRead] = None

    model_config = ConfigDict(from_attributes=True)

# --- 6. ALIAS & EXTENDED SCHEMAS ---
# Gán UserOut và UserResponse bằng UserRead để hỗ trợ tương thích ngược
UserOut = UserRead
UserResponse = UserRead

# --- FIX: Alias RoleResponse bằng RoleRead để khớp với API call ---
RoleResponse = RoleRead

class UserWithLogs(UserRead):
    logs: List[AuditLogRead] = []

# --- NEW: PAGINATION SCHEMA ---
# Schema này khớp với PaginatedResult bên Frontend
class UserPaginationResponse(BaseModel):
    items: List[UserResponse]
    total: int