# app/modules/audit_listener.py
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
from app.modules.users.models import AuditLog
from datetime import datetime
from uuid import UUID

def json_serializable(obj):
    """
    Chuẩn hóa dữ liệu sang kiểu JSON-safe (string/number).
    Xử lý các kiểu dữ liệu đặc thù như Datetime và UUID để tránh lỗi khi lưu vào JSONB.
    """
    if obj is None:
        return None
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, UUID):
        return str(obj)
    if isinstance(obj, (int, float, str, bool)):
        return obj
    if isinstance(obj, dict):
        return {str(k): json_serializable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [json_serializable(i) for i in obj]
    return str(obj)

def _handle_audit(session, flush_context, instances=None):
    """
    Hàm xử lý thu thập thay đổi và tạo bản ghi Audit Log.
    """
    # Lấy thông tin ngữ cảnh từ session.info (được set từ middleware/dependency)
    user_id = session.info.get("user_id")
    ip_address = session.info.get("ip_address")
    user_agent = session.info.get("user_agent")
    request_id = session.info.get("request_id")

    new_logs = []

    # Sử dụng context no_autoflush để ngăn chặn vòng lặp đệ quy khi truy cập thuộc tính lazy-load
    with session.no_autoflush:
        # --- KHỐI 1: XỬ LÝ INSERT ---
        for obj in session.new:
            if isinstance(obj, AuditLog):
                continue
                
            try:
                table_name = obj.__table__.name
                new_values = {
                    c.key: json_serializable(getattr(obj, c.key)) 
                    for c in inspect(obj).mapper.column_attrs
                }
                
                log = AuditLog(
                    user_id=user_id,
                    action="INSERT",
                    table_name=table_name,
                    record_id=str(getattr(obj, 'id', 'new')),
                    new_values=new_values,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    request_id=request_id
                )
                new_logs.append(log)
            except Exception:
                continue

        # --- KHỐI 2: XỬ LÝ UPDATE ---
        for obj in session.dirty:
            if isinstance(obj, AuditLog):
                continue
                
            try:
                state = inspect(obj)
                old_values = {}
                new_values = {}
                
                for attr in state.attrs:
                    hist = attr.load_history()
                    if hist.has_changes():
                        old_val = hist.deleted[0] if hist.deleted else None
                        new_val = hist.added[0] if hist.added else None
                        
                        if old_val != new_val:
                            old_values[attr.key] = json_serializable(old_val)
                            new_values[attr.key] = json_serializable(new_val)

                if old_values or new_values:
                    log = AuditLog(
                        user_id=user_id,
                        action="UPDATE",
                        table_name=obj.__table__.name,
                        record_id=str(getattr(obj, 'id', None)),
                        old_values=old_values,
                        new_values=new_values,
                        ip_address=ip_address,
                        user_agent=user_agent,
                        request_id=request_id
                    )
                    new_logs.append(log)
            except Exception:
                continue

        # --- KHỐI 3: XỬ LÝ DELETE ---
        for obj in session.deleted:
            if isinstance(obj, AuditLog):
                continue
                
            try:
                old_values = {
                    c.key: json_serializable(getattr(obj, c.key)) 
                    for c in inspect(obj).mapper.column_attrs
                }
                
                log = AuditLog(
                    user_id=user_id,
                    action="DELETE",
                    table_name=obj.__table__.name,
                    record_id=str(getattr(obj, 'id', None)),
                    old_values=old_values,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    request_id=request_id
                )
                new_logs.append(log)
            except Exception:
                continue

    # Thêm các log vào session hiện tại trước khi flush hoàn tất
    for log in new_logs:
        session.add(log)

def setup_audit_listener(session_factory=None):
    """
    Hàm đăng ký Listener vào class Session gốc.
    Đã đổi tên từ register_audit_listener để khớp với cấu hình hệ thống.
    """
    if not event.contains(Session, "before_flush", _handle_audit):
        event.listen(Session, "before_flush", _handle_audit)
        print("✅ [Audit Log] Listener đã được kích hoạt thành công trên ORM Session.")