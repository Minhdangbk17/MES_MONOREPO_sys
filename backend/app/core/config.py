# app/core/config.py
from typing import Optional, List, Union
from pydantic import Field, field_validator, ConfigDict, AnyHttpUrl, ValidationInfo
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # --- 1. API CONFIG (Cấu trúc cơ bản) ---
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "MES System"
    
    # Host/Port cho Main App
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    
    # --- 2. CORS CONFIG (Cửa khẩu miễn dịch) ---
    # Cho phép các nguồn tin cậy (Frontend) truy cập
    BACK_CORS_ORIGINS: List[Union[AnyHttpUrl, str]] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]
    
    # --- 3. DATABASE CONFIG (Trí nhớ dài hạn - PostgreSQL) ---
    # Sử dụng asyncpg cho hiệu năng cao với AsyncIO
    DATABASE_URL: str = Field(default="postgresql+asyncpg://postgres:admin@localhost:5432/mes_db")
    
    DB_POOL_SIZE: int = 20        # Số lượng kết nối thường trực
    DB_MAX_OVERFLOW: int = 10     # Số lượng kết nối tràn (khi quá tải)
    DB_POOL_TIMEOUT: int = 30     # Thời gian chờ kết nối
    DB_POOL_RECYCLE: int = 3600   # Tái tạo kết nối sau 1 giờ để tránh lỗi stale connection
    DB_ECHO_LOG: bool = False     # Log SQL query (tắt trên production)
    
    # --- 4. SECURITY CONFIG (Hệ miễn dịch - JWT) ---
    SECRET_KEY: str = Field(default="Minhdang18")
    REFRESH_SECRET_KEY: Optional[str] = None
    
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- 5. ACCOUNT LOCKOUT POLICY (Phản xạ phòng vệ) ---
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_TIME_MINUTES: int = 30

    # --- 6. REDIS CONFIG (Hệ thần kinh & Event Bus) ---
    # Đây là bổ sung quan trọng để hệ thống trở thành "Organic Event-Driven"
    # Dùng cho: Event Bus (Pub/Sub), Background Tasks (Celery/Rq), Caching
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    # Cấu hình Pydantic Settings
    model_config = ConfigDict(
        env_file=".env", 
        case_sensitive=True, 
        extra="ignore"
    )

    # --- VALIDATORS & COMPUTED FIELDS ---

    @field_validator("REFRESH_SECRET_KEY", mode="before")
    @classmethod
    def set_refresh_secret_key(cls, v: Optional[str], info: ValidationInfo) -> str:
        # Nếu không cấu hình Refresh Secret Key riêng, dùng chung với Secret Key chính
        if v is None:
            # Lưu ý: info.data có thể chưa đầy đủ ở mode='before', nên cần xử lý an toàn
            return info.data.get("SECRET_KEY", "Minhdang18")
        return v

    @property
    def REDIS_URL(self) -> str:
        """
        Tự động tạo Connection String cho Redis dựa trên các tham số rời rạc.
        Giúp các thư viện như aioredis hoặc Celery kết nối dễ dàng.
        """
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

# Khởi tạo Settings (Load từ .env)
settings = Settings()

# --- EXPORTS ---
# Xuất các biến global để module khác import gọn gàng
# Ví dụ: from app.core.config import DATABASE_URL, REDIS_URL

# Database
DATABASE_URL = str(settings.DATABASE_URL)
DB_POOL_SIZE = settings.DB_POOL_SIZE
DB_MAX_OVERFLOW = settings.DB_MAX_OVERFLOW
DB_POOL_TIMEOUT = settings.DB_POOL_TIMEOUT
DB_POOL_RECYCLE = settings.DB_POOL_RECYCLE
DB_ECHO_LOG = settings.DB_ECHO_LOG

# Security
SECRET_KEY = settings.SECRET_KEY
REFRESH_SECRET_KEY = settings.REFRESH_SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS
MAX_LOGIN_ATTEMPTS = settings.MAX_LOGIN_ATTEMPTS
LOCKOUT_TIME_MINUTES = settings.LOCKOUT_TIME_MINUTES

# App Info
API_V1_STR = settings.API_V1_STR
PROJECT_NAME = settings.PROJECT_NAME
BACKEND_HOST = settings.BACKEND_HOST
BACKEND_PORT = settings.BACKEND_PORT
BACK_CORS_ORIGINS = settings.BACK_CORS_ORIGINS

# Redis / Event Bus
REDIS_HOST = settings.REDIS_HOST
REDIS_PORT = settings.REDIS_PORT
REDIS_URL = settings.REDIS_URL