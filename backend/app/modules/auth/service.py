# app/modules/auth/service.py
from datetime import timedelta
from uuid import uuid4
from typing import Dict, Any

# --- Import thư viện JWT (sử dụng python-jose để đồng bộ) ---
from jose import jwt, JWTError 

from fastapi import HTTPException, status
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import security
from app.core.config import settings
from app.modules.users.models import User
from app.modules.auth.models import RefreshToken

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def login(self, username: str, password: str) -> Dict[str, Any]:
        """
        Xử lý đăng nhập: Kiểm tra user, mật khẩu, khóa tài khoản và tạo token.
        """
        # 1. Tìm user kèm roles để đưa vào claim token
        query = select(User).options(
            selectinload(User.roles)
        ).where(User.username == username)
        
        result = await self.db.execute(query)
        user = result.scalars().first()

        # 2. Kiểm tra User tồn tại
        if not user:
            # Có thể thêm fake verify để chống timing attack nếu cần
            # await security.verify_password(password, "fake_hash") 
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Thông tin đăng nhập không chính xác."
            )

        # 3. Kiểm tra Lockout (Tài khoản bị khóa tạm thời)
        # [FIX] Sử dụng Naive UTC để so sánh thời gian với DB
        now_naive = security.get_utc_now_naive()
        
        if user.locked_until and user.locked_until > now_naive:
            wait_seconds = (user.locked_until - now_naive).seconds
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tài khoản bị tạm khóa. Vui lòng thử lại sau {wait_seconds} giây."
            )

        # 4. Kiểm tra Password
        if not await security.verify_password(password, user.hashed_password):
            user.login_attempts += 1
            max_attempts = 5 
            
            # Logic khóa tài khoản nếu sai quá nhiều lần
            if user.login_attempts >= max_attempts:
                lock_duration = 15 # phút
                # [FIX] Tính thời gian khóa bằng Naive Time
                user.locked_until = now_naive + timedelta(minutes=lock_duration)
                user.login_attempts = 0
                await self.db.commit()
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Mật khẩu sai quá {max_attempts} lần. Tài khoản bị khóa {lock_duration} phút."
                )
            
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Thông tin đăng nhập không chính xác."
            )

        # 5. Reset counters và kiểm tra Active
        if not user.is_active:
             raise HTTPException(status_code=400, detail="Tài khoản đã bị vô hiệu hóa.")
             
        user.login_attempts = 0
        user.locked_until = None
        
        # 6. Tạo Tokens
        family_id = uuid4()
        
        # [FIX CRITICAL 1] Nhúng token_version và roles vào Access Token.
        # Điều này giúp security.py verify thành công và không trả về 401.
        current_version = getattr(user, "token_version", 0)
        
        access_token = security.create_access_token(
            subject=user.id, 
            data={
                "roles": [r.name for r in user.roles],
                "version": current_version 
            } 
        )
        
        # Tạo Refresh Token (Opaque String)
        refresh_token_raw = security.generate_random_token_string() 
        refresh_token_hash = security.hash_token(refresh_token_raw)
        
        # [FIX CRITICAL 2] Sử dụng hàm helper lấy thời gian Naive UTC.
        # Sửa lỗi "can't subtract offset-naive and offset-aware datetimes" của asyncpg.
        expires_at_naive = security.get_expiration_time_naive(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
        db_refresh_token = RefreshToken(
            user_id=user.id,
            token_hash=refresh_token_hash,
            family_id=family_id,
            expires_at=expires_at_naive, # Dùng biến Naive đã fix
            status="active"
        )
        self.db.add(db_refresh_token)
        
        await self.db.commit()
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token_raw,
            "token_type": "bearer",
            "user": user
        }

    async def refresh_token(self, raw_refresh_token: str) -> Dict[str, Any]:
        """
        Cấp lại Access Token mới bằng Refresh Token (Rotation).
        """
        # 1. Hash token gửi lên để tìm trong DB
        token_hash = security.hash_token(raw_refresh_token)
        
        query = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        result = await self.db.execute(query)
        db_token = result.scalars().first()
        
        if not db_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token."
            )

        # 2. Reuse Detection (Phát hiện dùng lại token cũ)
        if db_token.status in ["used", "revoked"]:
            # Nếu phát hiện tấn công, thu hồi toàn bộ family
            await self._revoke_family(db_token.family_id)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Security alert: Token reused. All sessions revoked."
            )

        # 3. Kiểm tra hạn sử dụng
        # [FIX] So sánh với Naive UTC (vì cột expires_at trong DB là Naive)
        if db_token.expires_at < security.get_utc_now_naive():
            db_token.status = "revoked"
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expired."
            )

        # 4. Rotation (Xoay vòng token)
        # Đánh dấu token cũ là đã sử dụng
        db_token.status = "used"
        
        # [FIX] Load lại User kèm Roles để tạo Access Token mới có đủ quyền mới nhất
        query_user = select(User).options(selectinload(User.roles)).where(User.id == db_token.user_id)
        result_user = await self.db.execute(query_user)
        user = result_user.scalars().first()
        
        if not user:
             raise HTTPException(status_code=401, detail="User not found")

        # [FIX] Tạo Access Token mới chứa version và roles
        current_version = getattr(user, "token_version", 0)
        
        new_access_token = security.create_access_token(
            subject=user.id,
            data={
                "roles": [r.name for r in user.roles],
                "version": current_version
            }
        )
        
        # Tạo Refresh Token mới (New Child)
        new_refresh_token_raw = security.generate_random_token_string()
        new_refresh_hash = security.hash_token(new_refresh_token_raw)
        
        # [FIX] Tính thời gian hết hạn Naive cho token mới
        new_expires_at = security.get_expiration_time_naive(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

        new_db_token = RefreshToken(
            user_id=user.id,
            token_hash=new_refresh_hash,
            family_id=db_token.family_id, # Giữ nguyên Family ID để track chuỗi
            expires_at=new_expires_at,    # Timezone fix
            status="active"
        )
        
        self.db.add(new_db_token)
        await self.db.commit()
        
        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token_raw,
            "token_type": "bearer"
        }

    async def _revoke_family(self, family_id: Any):
        """Helper để thu hồi toàn bộ token trong cùng một chuỗi đăng nhập."""
        statement = (
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id)
            .values(status="revoked")
        )
        await self.db.execute(statement)
        await self.db.commit()