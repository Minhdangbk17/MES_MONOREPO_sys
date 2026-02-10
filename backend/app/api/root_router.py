# backend/app/api/root_router.py
from fastapi import APIRouter

# Import router từ các module chức năng
from app.modules.auth.api import router as auth_router
from app.modules.users.api import router as users_router
# --- ADD: Import Router Audit ---
from app.modules.audit.api import router as audit_router 
from app.modules.production_design.api import router as production_design_router
# Khởi tạo router gốc
# Lưu ý: Chúng ta không đặt prefix "/api/v1" ở đây để router này linh hoạt hơn.
# Việc gán "/api/v1" sẽ được thực hiện tại main.py khi include_router.
api_router = APIRouter()

# --- 1. Module Auth ---
# Nếu main.py dùng prefix="/api/v1", endpoint sẽ là: /api/v1/auth/...
api_router.include_router(
    auth_router, 
    prefix="/auth", 
    tags=["Authentication"]
)

# --- 2. Module Users ---
# Endpoint: /api/v1/users/...
api_router.include_router(
    users_router, 
    prefix="/users", 
    tags=["Users Management"]
)

# --- 3. Module Audit Logs (FIX LỖI 404) ---
# Endpoint: /api/v1/audit-logs/...
api_router.include_router(
    audit_router,
    prefix="/audit-logs",
    tags=["Audit Logs"]
)
api_router.include_router(production_design_router, prefix="/production-designs", tags=["Production Design"])
# --- Future Modules (MES/FLIS) ---
# Tích hợp dễ dàng bằng cách thêm các router mới vào đây.