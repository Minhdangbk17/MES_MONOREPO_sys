# app/core/config.py
from typing import Optional, List, Union
from pydantic import Field, field_validator, ConfigDict, AnyHttpUrl
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # --- API CONFIG ---
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "MES System"
    
    # Thêm Host/Port để main.py có thể tham chiếu
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    
    # --- CORS CONFIG ---
    # Thêm danh sách các domain được phép truy cập để sửa lỗi AttributeError
    BACK_CORS_ORIGINS: List[Union[AnyHttpUrl, str]] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]
    
    # --- DATABASE CONFIG ---
    DATABASE_URL: str = Field(default="postgresql+asyncpg://postgres:admin@localhost:5432/mes_db")
    
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600
    DB_ECHO_LOG: bool = False
    
    # --- SECURITY CONFIG ---
    SECRET_KEY: str = Field(default="Minhdang18")
    REFRESH_SECRET_KEY: Optional[str] = None
    
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- ACCOUNT LOCKOUT POLICY ---
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_TIME_MINUTES: int = 30

    # Cấu hình Pydantic Settings
    model_config = ConfigDict(
        env_file=".env", 
        case_sensitive=True, 
        extra="ignore"
    )

    @field_validator("REFRESH_SECRET_KEY", mode="before")
    @classmethod
    def set_refresh_secret_key(cls, v: Optional[str], info) -> str:
        if v is None:
            # Lấy SECRET_KEY từ dữ liệu đã load nếu REFRESH_SECRET_KEY trống
            return info.data.get("SECRET_KEY", "Minhdang18")
        return v

settings = Settings()

# --- EXPORTS ---
# Giúp các module khác import trực tiếp qua config (VD: from app.core.config import DATABASE_URL)
DATABASE_URL = str(settings.DATABASE_URL)
SECRET_KEY = settings.SECRET_KEY
REFRESH_SECRET_KEY = settings.REFRESH_SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS
MAX_LOGIN_ATTEMPTS = settings.MAX_LOGIN_ATTEMPTS
LOCKOUT_TIME_MINUTES = settings.LOCKOUT_TIME_MINUTES
API_V1_STR = settings.API_V1_STR
BACK_CORS_ORIGINS = settings.BACK_CORS_ORIGINS