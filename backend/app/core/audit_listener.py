from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
import json

from app.modules.users.models import AuditLog, User
import uuid6

def get_model_changes(instance):
    """Bóc tách thay đổi của các trường dữ liệu"""
    inspected = inspect(instance)
    old_data = {}
    new_data = {}
    
    for attr in inspected.mapper.column_attrs:
        state = inspected.attrs.get(attr.key)
        if state.history.has_changes():
            # Lấy giá trị cũ (nếu có)
            old_data[attr.key] = state.history.deleted[0] if state.history.deleted else None
            # Lấy giá trị mới
            new_data[attr.key] = state.value
            
    return old_data, new_data

def register_audit_listener(engine):
    """Đăng ký listener cho sự kiện sau khi commit hoặc flush"""
    
    @event.listens_for(Session, "after_flush")
    def receive_after_flush(session, flush_context):
        # Lấy user_id từ info của session (được set lúc gọi API)
        user_id = session.info.get("user_id")
        
        for instance in session.new:
            if isinstance(instance, AuditLog): continue
            
            # Ghi log cho hành động INSERT
            _, new_val = get_model_changes(instance)
            log = AuditLog(
                id=uuid6.uuid7(),
                user_id=user_id,
                action="INSERT",
                target_table=instance.__tablename__,
                target_id=str(getattr(instance, "id", "N/A")),
                new_value=new_val
            )
            session.add(log)

        for instance in session.dirty:
            if isinstance(instance, AuditLog): continue
            
            # Ghi log cho hành động UPDATE
            old_val, new_val = get_model_changes(instance)
            if old_val or new_val:
                log = AuditLog(
                    id=uuid6.uuid7(),
                    user_id=user_id,
                    action="UPDATE",
                    target_table=instance.__tablename__,
                    target_id=str(getattr(instance, "id", "N/A")),
                    old_value=old_val,
                    new_value=new_val
                )
                session.add(log)

        for instance in session.deleted:
            if isinstance(instance, AuditLog): continue
            
            # Ghi log cho hành động DELETE
            old_data = {c.key: getattr(instance, c.key) for c in inspect(instance).mapper.column_attrs}
            log = AuditLog(
                id=uuid6.uuid7(),
                user_id=user_id,
                action="DELETE",
                target_table=instance.__tablename__,
                target_id=str(getattr(instance, "id", "N/A")),
                old_value=old_data
            )
            session.add(log)