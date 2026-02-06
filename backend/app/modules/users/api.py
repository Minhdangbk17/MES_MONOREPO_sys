# app/modules/users/api.py
from datetime import datetime
from typing import List, Annotated
from uuid import UUID
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, PermissionChecker
from app.modules.users.models import User
from app.modules.users.schemas import (
    UserResponse,
    UserCreate,
    UserUpdate,
    UserPreferenceUpdate,
    RoleResponse, 
    RolePermissionsUpdate,
    UserPaginationResponse # <--- NEW: Import Schema phân trang
)
from app.modules.users.services import UserService

router = APIRouter(tags=["Users Management"])
roles_router = APIRouter(tags=["Roles Management"])
auth_router = APIRouter(tags=["Auth"]) 

# --- DEPENDENCY INJECTION ---
async def get_user_service(db: Annotated[AsyncSession, Depends(get_db)]) -> UserService:
    return UserService(db)

# --- SCHEMAS LOCAL (Fix UI Issues) ---
class PermissionDTO(BaseModel):
    id: UUID
    name: str
    module: str
    description: str | None = None

class RoleResponseFrontend(BaseModel):
    id: UUID
    name: str
    label: str  
    description: str | None = None
    permissions: List[PermissionDTO] = []

class UserResponseWithPermissions(UserResponse):
    permissions: List[str] = [] 

# --- SCHEMA AUDIT LOG ---
class AuditLogResponse(BaseModel):
    id: UUID
    user_id: UUID | None
    action: str
    table_name: str | None = None 
    target_id: UUID | None = None
    changes: dict | None = None
    created_at: datetime
    
    class Config:
        from_attributes = True

# --- OVERRIDE AUTH/ME ---
@auth_router.get("/me", response_model=UserResponseWithPermissions)
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    """
    Lấy thông tin user hiện tại kèm theo danh sách quyền phẳng.
    """
    perms = set()
    for role in current_user.roles:
        for perm in role.permissions:
            perms.add(perm.name)
    
    current_user.permissions = list(perms)
    return current_user

# --- 1. API QUẢN LÝ QUYỀN (PERMISSIONS) ---

@roles_router.get("/permissions", response_model=List[dict])
async def get_all_permissions(
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:manage"))]
):
    permissions = await service.get_all_permissions()
    return [
        {"id": p.id, "name": p.name, "module": p.module, "description": p.description} 
        for p in permissions
    ]

@roles_router.patch("/{role_id}/permissions")
async def update_role_permissions(
    role_id: UUID,
    body: RolePermissionsUpdate, 
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:manage"))]
):
    service.db.info["user_id"] = current_user.id
    result = await service.update_role_permissions(role_id, body.permission_ids)
    return result

# --- 2. API QUẢN LÝ ROLES ---

@roles_router.get("/", response_model=List[RoleResponseFrontend])
async def list_roles(
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:view"))]
):
    roles = await service.get_all_roles()
    return [
        {
            "id": r.id,
            "name": r.name,
            "label": r.name, 
            "description": r.description,
            "permissions": r.permissions
        }
        for r in roles
    ]

# --- 3. API QUẢN LÝ USER ---

# --- LEGACY ROUTES (Hỗ trợ Frontend cũ) ---
@router.get("/roles", response_model=List[RoleResponseFrontend], include_in_schema=False)
async def list_roles_legacy(
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:view"))]
):
    roles = await service.get_all_roles()
    return [
        {
            "id": r.id,
            "name": r.name,
            "label": r.name,
            "description": r.description,
            "permissions": r.permissions
        }
        for r in roles
    ]

@router.get("/permissions", response_model=List[dict], include_in_schema=False)
async def get_all_permissions_legacy(
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:manage"))]
):
    permissions = await service.get_all_permissions()
    return [
        {"id": p.id, "name": p.name, "module": p.module, "description": p.description} 
        for p in permissions
    ]

@router.patch("/roles/{role_id}/permissions", include_in_schema=False)
async def update_role_permissions_legacy(
    role_id: UUID,
    body: RolePermissionsUpdate,
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:manage"))]
):
    service.db.info["user_id"] = current_user.id
    return await service.update_role_permissions(role_id, body.permission_ids)
# -------------------------------------------

# --- CẬP NHẬT CHÍNH: Thay đổi Response Model và thêm params Sort ---
@router.get("/", response_model=UserPaginationResponse)
async def list_users(
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:view"))],
    search: str | None = Query(None, description="Tìm kiếm theo Username, Email hoặc Tên"),
    skip: int = 0,
    limit: int = 100,
    sort_by: str = Query("created_at", description="Trường cần sắp xếp (username, email, full_name, created_at)"), # <--- NEW
    sort_desc: bool = Query(True, description="True = Giảm dần (DESC), False = Tăng dần (ASC)") # <--- NEW
):
    """
    Lấy danh sách user (kèm Roles) có hỗ trợ tìm kiếm, phân trang và sắp xếp.
    Trả về: { items: [], total: int }
    """
    return await service.get_users_with_roles(
        search=search, 
        skip=skip, 
        limit=limit,
        sort_by=sort_by,   # <--- Truyền xuống Service
        sort_desc=sort_desc # <--- Truyền xuống Service
    )

@router.post("/", response_model=UserResponse)
async def create_user(
    user_in: UserCreate,
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:create"))]
):
    service.db.info["user_id"] = current_user.id
    return await service.create_user_with_roles(user_in)

@router.patch("/{user_id}/toggle-status")
async def toggle_user_status(
    user_id: UUID,
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:manage"))]
):
    service.db.info["user_id"] = current_user.id
    return await service.toggle_user_status(user_id)

@router.patch("/me/preferences")
async def update_my_settings(
    pref_in: UserPreferenceUpdate,
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(get_current_active_user)]
):
    service.db.info["user_id"] = current_user.id
    await service.update_preferences(current_user.id, pref_in)
    return {"status": "success", "message": "Đã cập nhật tùy chọn cá nhân"}

@router.get("/{user_id}/audit", response_model=List[AuditLogResponse])
async def get_user_history(
    user_id: UUID,
    service: Annotated[UserService, Depends(get_user_service)],
    current_user: Annotated[User, Depends(PermissionChecker("users:manage"))],
    skip: int = 0,
    limit: int = 20,
    start_date: datetime | None = None,
    end_date: datetime | None = None
):
    return await service.get_audit_logs(user_id, skip, limit, start_date, end_date)