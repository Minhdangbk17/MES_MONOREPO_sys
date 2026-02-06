# app/modules/users/models.py
import uuid6
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Table, Uuid, JSON, Integer, Text
from sqlalchemy.orm import relationship
from app.core.database import Base

# --- BẢNG TRUNG GIAN (ASSOCIATION TABLES) ---
role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", Uuid(as_uuid=True), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)

user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

class Permission(Base):
    __tablename__ = "permissions"
    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    module = Column(String(50), nullable=False)
    roles = relationship("Role", secondary=role_permissions, back_populates="permissions")

class Role(Base):
    __tablename__ = "roles"
    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    
    # CẬP NHẬT: Thêm lazy="selectin" để tự động load permissions trong môi trường Async
    permissions = relationship(
        "Permission", 
        secondary=role_permissions, 
        back_populates="roles", 
        lazy="selectin"
    )
    
    users = relationship("User", secondary=user_roles, back_populates="roles")

class User(Base):
    __tablename__ = "users"
    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    
    # --- CÁC CỘT BẢO MẬT BỔ SUNG ĐỂ FIX LỖI ATTRIBUTEERROR ---
    login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    token_version = Column(Integer, default=1, nullable=False) # Dùng để đá user ra khi admin đổi pass
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Khuyến nghị: Có thể thêm lazy="selectin" ở đây nếu thường xuyên lấy Roles theo User
    roles = relationship("Role", secondary=user_roles, back_populates="users", lazy="selectin")
    
    preferences = relationship(
        "UserPreference", 
        back_populates="user", 
        uselist=False, 
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    logs = relationship("AuditLog", back_populates="user", lazy="noload")

class UserPreference(Base):
    __tablename__ = "user_preferences"
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    theme = Column(String, default="light")
    language = Column(String, default="vi")
    sidebar_collapsed = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("User", back_populates="preferences")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String, nullable=False)
    table_name = Column(String, nullable=True)
    record_id = Column(String, nullable=True)
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    request_id = Column(String(50), nullable=True, index=True)
    user = relationship("User", back_populates="logs")