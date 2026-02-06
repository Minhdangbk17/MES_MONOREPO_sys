# app/core/database.py
import uuid
from fastapi import Request
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings

# --- Bước 1: Logic nhận diện SQLite ---
# SQLite cần cấu hình 'check_same_thread': False để hoạt động ổn định trong môi trường Async
connect_args = {}
if "sqlite" in str(settings.DATABASE_URL):
    connect_args = {"check_same_thread": False}

# --- Bước 2: Cấu hình create_async_engine ---
# Engine thông minh: Tự động Ping kết nối và quản lý Connection Pool bền bỉ
engine = create_async_engine(
    str(settings.DATABASE_URL),
    echo=settings.DB_ECHO_LOG,      # Bật/tắt log SQL từ file config
    future=True,                    # Đảm bảo sử dụng API theo chuẩn SQLAlchemy 2.0
    pool_pre_ping=True,             # Cơ chế tự động kiểm tra kết nối sống trước khi dùng
    connect_args=connect_args,      # Cấu hình đặc thù cho SQLite (nếu có)
)

# 2. Cấu hình Session Factory
SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

# 3. Base Model làm nền tảng cho các bảng (Users, Roles, AuditLog,...)
class Base(DeclarativeBase):
    pass

# 4. Dependency Injection: Cung cấp Session cho API 
# Đã cập nhật để thu thập Context (IP, User-Agent, Request ID) hỗ trợ Audit Listener tự động
async def get_db(request: Request):
    async with SessionLocal() as session:
        # 1. Thu thập thông tin ngữ cảnh từ Request
        user_agent = request.headers.get("User-Agent", "Unknown")
        ip_address = request.client.host if request.client else "127.0.0.1"
        
        # 2. Tạo Request ID duy nhất để định danh phiên làm việc
        request_id = str(uuid.uuid4())
        
        # 3. Lấy User ID (được gắn bởi Auth Middleware sau khi verify JWT)
        user_id = getattr(request.state, "user_id", None)
        
        # 4. Đóng gói thông tin vào session.info
        # Dictionary này sẽ được Audit Listener đọc để ghi log tự động
        session.info.update({
            "user_id": user_id,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "request_id": request_id
        })
        
        try:
            yield session
        finally:
            await session.close()