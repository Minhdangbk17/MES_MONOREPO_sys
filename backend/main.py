# main.py
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

# Import Core components
from app.core.config import settings
from app.core.database import engine
# Import Exception Handlers
from app.core.exceptions import (
    http_exception_handler,
    validation_exception_handler,
    global_exception_handler
)
# Import Root Router
from app.api.root_router import api_router 
# Import Roles & Auth Router
from app.modules.users.api import roles_router, auth_router
# Import Listener for Audit Log
from app.modules.audit_listener import setup_audit_listener
# Import Socket Manager (Hệ thần kinh)
from app.core.socket_manager import manager

# Setup Logging chuẩn
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mes.core")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages application lifecycle:
    1. Initialize Audit Log listeners.
    2. Connection management (Redis, Database).
    """
    # 1. STARTUP
    logger.info("🚀 [STARTUP] Initializing MES System...")
    
    # Initialize Audit Log: Tracks DB changes automatically
    setup_audit_listener(engine)
    logger.info("✅ [Audit Log] Listener activated.")
    
    # KẾT NỐI HỆ THẦN KINH (Redis Pub/Sub)
    # Đây là bước quan trọng để SocketManager bắt đầu lắng nghe sự kiện từ BOMService
    await manager.connect_redis()
    logger.info("👂 [SOCKET] Connected to Nervous System (Redis Pub/Sub).")
    
    logger.info(f"🚀 [MES System] Backend ready at {settings.BACKEND_HOST}:{settings.BACKEND_PORT}")
    
    yield 
    
    # 2. SHUTDOWN
    logger.info("🛑 [SHUTDOWN] Closing connections...")
    await manager.close_redis()
    logger.info("✅ [SHUTDOWN] Cleanup complete.")

# Initialize FastAPI App
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="MES System & Fabric Inspection (FLIS) - Monorepo Architecture",
    version="1.0.0",
    lifespan=lifespan,
    # This ensures /docs points to the correct place even behind a proxy
    docs_url="/docs",
    redoc_url="/redoc"
)

# --- 1. EXCEPTION HANDLERS ---
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

# --- 2. CORS MIDDLEWARE ---
# Use settings for origins to keep it environment-agnostic
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.BACK_CORS_ORIGINS] if settings.BACK_CORS_ORIGINS else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. ROUTER REGISTRATION ---
# CRITICAL FIX: Explicitly set the prefix here if api_router doesn't have it.
# This aligns your code with your test attempts for '/api/v1/...'
# --- FIX: Đăng ký auth_router TRƯỚC api_router để override /auth/me ---
app.include_router(auth_router, prefix=f"{settings.API_V1_STR}/auth")
app.include_router(api_router, prefix=settings.API_V1_STR)
app.include_router(roles_router, prefix=f"{settings.API_V1_STR}/roles")

@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to MES System API (FLIS)",
        "status": "Running",
        "version": "1.0.0",
        "docs": "/docs"
    }

if __name__ == "__main__":
    # Use settings for host and port for flexibility
    uvicorn.run(
        "main:app", 
        host=settings.BACKEND_HOST if hasattr(settings, 'BACKEND_HOST') else "0.0.0.0", 
        port=settings.BACKEND_PORT if hasattr(settings, 'BACKEND_PORT') else 8000, 
        reload=True
    )