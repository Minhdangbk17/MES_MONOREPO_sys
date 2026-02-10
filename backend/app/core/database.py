# app/core/database.py
import uuid
import logging
import json
from typing import List, Dict, Any
from fastapi import Request
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Session
from app.core.config import settings

# Logger cho Database & Event System
logger = logging.getLogger("db.session")

# --- Bước 1: Logic nhận diện SQLite & Cấu hình ---
connect_args = {}
if "sqlite" in str(settings.DATABASE_URL):
    connect_args = {"check_same_thread": False}

# --- Bước 2: Cấu hình Engine & Session ---
engine = create_async_engine(
    str(settings.DATABASE_URL),
    echo=settings.DB_ECHO_LOG,
    future=True,
    pool_pre_ping=True,
    connect_args=connect_args,
    # Tối ưu pool size cho production
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=settings.DB_POOL_RECYCLE,
)

SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

# --- Bước 3: Base Model ---
class Base(DeclarativeBase):
    pass

# --- Bước 4: Transactional Event Handling (CƠ CHẾ MỚI) ---
# Cơ chế này đảm bảo sự kiện chỉ được gửi đi KHI VÀ CHỈ KHI transaction thành công.

def dispatch_events_after_commit(session: Session):
    """
    Hook chạy SAU KHI commit thành công.
    Lấy danh sách sự kiện từ 'staging_events' và đẩy vào Redis.
    """
    # Lưu ý: session.info là dict, tồn tại suốt vòng đời session
    staged_events: List[Dict[str, Any]] = session.info.get("staging_events", [])
    
    if not staged_events:
        return

    # TODO: Kết nối Redis ở đây để publish
    # Trong môi trường thực tế, ta sẽ import redis_client global hoặc dùng dependency
    # Ở đây tôi dùng logger để mô phỏng việc Dispatch
    
    try:
        # Giả lập gửi event vào Redis Pub/Sub
        # await redis.publish("mes_system_events", json.dumps(event))
        # Lưu ý: Hook này chạy đồng bộ (sync), nên nếu dùng thư viện async redis 
        # cần cẩn thận hoặc dùng background task.
        # Giải pháp an toàn nhất: Đẩy vào một thread-safe queue hoặc dùng thư viện sync redis cho việc publish nhẹ.
        
        count = len(staged_events)
        logger.info(f"🚀 [EVENT BUS] Dispatching {count} events after commit.")
        
        for event_data in staged_events:
            event_name = event_data.get("event", "UNKNOWN")
            # print(f"   -> Published: {event_name}") 
            # Đoạn này sau này sẽ thay bằng: redis_client.publish("mes_system_events", json.dumps(event_data))
            
        # Dọn dẹp hàng chờ sau khi gửi
        session.info["staging_events"] = []
        
    except Exception as e:
        logger.error(f"❌ [EVENT BUS] Failed to dispatch events: {e}")

def clear_events_after_rollback(session: Session):
    """
    Hook chạy SAU KHI rollback.
    Hủy bỏ toàn bộ sự kiện đang chờ, tránh gửi tin giả.
    """
    staged_events = session.info.get("staging_events", [])
    if staged_events:
        count = len(staged_events)
        logger.warning(f"🛑 [EVENT BUS] Transaction rolled back. Discarded {count} staged events.")
        session.info["staging_events"] = []

# Đăng ký Event Listeners cho Session Sync (lớp dưới của AsyncSession)
# SQLAlchemy AsyncSession thực chất wrap SyncSession, events vẫn bind vào SyncSession class
event.listen(Session, "after_commit", dispatch_events_after_commit)
event.listen(Session, "after_rollback", clear_events_after_rollback)


# --- Bước 5: Dependency Injection (Updated) ---
async def get_db(request: Request):
    async with SessionLocal() as session:
        # 1. Thu thập Context
        user_agent = request.headers.get("User-Agent", "Unknown")
        ip_address = request.client.host if request.client else "127.0.0.1"
        request_id = str(uuid.uuid4())     
        user_id = getattr(request.state, "user_id", None) 
        
        # 2. Khởi tạo Session Info & Staging Queue
        session.info.update({
            "user_id": user_id,  # Giá trị này sẽ là UUID hoặc None
            "ip_address": ip_address,
            "user_agent": user_agent,
            "request_id": request_id,
            "staging_events": [] 
        })
        
        try:
            yield session
        except Exception as e:
            await session.rollback()
            raise e
        finally:
            await session.close()