# app/modules/audit/api.py
from typing import List, Optional, Annotated
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, asc

from app.core.database import get_db
from app.core.security import PermissionChecker
from app.modules.users.models import User, AuditLog  # Import Model từ Users module (nơi đang chứa AuditLog)
from app.modules.users.schemas import AuditLogRead  # Import Schema hiển thị

# Khởi tạo Router với tag "Audit Logs"
router = APIRouter(tags=["Audit Logs"])

@router.get("/", response_model=List[AuditLogRead])
async def read_audit_logs(
    # --- Dependencies (Đưa lên đầu để tránh lỗi SyntaxError) ---
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(PermissionChecker("audit:view"))], # Yêu cầu quyền xem log

    # --- Query Parameters (Có default value, phải đặt sau tham số bắt buộc) ---
    skip: int = Query(0, ge=0, description="Số lượng bản ghi bỏ qua (Offset)"),
    limit: int = Query(100, ge=1, le=1000, description="Số lượng bản ghi tối đa (Limit)"),
    action: Optional[str] = Query(None, description="Lọc theo hành động (Create, Update, Delete...)"),
    sort_by: str = Query("created_at", description="Trường cần sắp xếp"),
    sort_desc: bool = Query(True, description="Sắp xếp giảm dần (True) hay tăng dần (False)"),
):
    """
    API lấy danh sách Audit Logs toàn hệ thống.
    Hỗ trợ lọc theo action, phân trang và sắp xếp động.
    """
    
    # 1. Khởi tạo Query cơ bản
    query = select(AuditLog)

    # 2. Áp dụng bộ lọc (Filter)
    if action:
        query = query.where(AuditLog.action == action)

    # 3. Xử lý Sắp xếp (Sorting)
    # Kiểm tra xem trường sort_by có tồn tại trong Model không để tránh lỗi
    if hasattr(AuditLog, sort_by):
        sort_column = getattr(AuditLog, sort_by)
    else:
        # Fallback về created_at nếu trường không hợp lệ
        sort_column = AuditLog.created_at

    if sort_desc:
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(asc(sort_column))

    # 4. Áp dụng Phân trang (Pagination)
    query = query.offset(skip).limit(limit)

    # 5. Thực thi truy vấn
    result = await db.execute(query)
    logs = result.scalars().all()

    return logs