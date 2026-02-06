# app/modules/auth/api.py
from typing import Annotated
from fastapi import APIRouter, Depends, Body, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.modules.users import schemas as user_schemas
from app.modules.users.models import User
from app.modules.auth.service import AuthService

router = APIRouter(tags=["Authentication"])

# --- DEPENDENCY INJECTION ---
async def get_auth_service(db: Annotated[AsyncSession, Depends(get_db)]) -> AuthService:
    return AuthService(db)

# --- ROUTES ---

@router.post("/login", response_model=user_schemas.TokenSchema)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    """
    Đăng nhập hệ thống.
    Logic kiểm tra Lockout, verify password và tạo token nằm tại Service.
    """
    return await service.login(
        username=form_data.username, 
        password=form_data.password
    )

@router.post("/refresh", response_model=user_schemas.TokenSchema)
async def refresh_token(
    refresh_token: Annotated[str, Body(embed=True)],
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    """
    Lấy Access Token mới từ Refresh Token.
    Logic Token Rotation và Reuse Detection (chống hack) nằm tại Service.
    """
    return await service.refresh_token(refresh_token)

@router.get("/me", response_model=user_schemas.UserOut)
async def get_me(current_user: User = Depends(get_current_active_user)):
    """
    Lấy thông tin user hiện tại (đang đăng nhập).
    Giữ nguyên dependency get_current_active_user vì nó độc lập với Service Layer.
    """
    return current_user