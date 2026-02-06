# app/modules/auth/models.py
import uuid6
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Uuid, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base

class RefreshToken(Base):
    """
    Quản lý trạng thái các Refresh Token đã phát hành.
    Hỗ trợ cơ chế Token Rotation và Detection (Phát hiện trộm Token).
    """
    __tablename__ = "refresh_tokens"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    
    # Liên kết với bảng User (Import từ app.modules.users.models)
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Không lưu chuỗi thô (plain text), chỉ lưu bản Hash để bảo vệ dữ liệu nếu DB bị lộ
    token_hash = Column(String, nullable=False, unique=True, index=True)
    
    # Trạng thái Token: 'active', 'revoked', 'used'
    # 'active': Token đang hoạt động hợp lệ.
    # 'revoked': Token đã bị Admin hoặc người dùng thu hồi thủ công.
    # 'used': Token đã được dùng để đổi Access Token mới (theo cơ chế Rotation).
    status = Column(String, default="active", nullable=False)
    
    # Family ID: Nhóm các token trong cùng một chuỗi phiên đăng nhập (Session). 
    # Nếu một token cũ ('used') trong chuỗi bị sử dụng lại -> Cả chuỗi bị thu hồi ngay lập tức (Phát hiện trộm).
    family_id = Column(Uuid(as_uuid=True), nullable=False, index=True)
    
    # Thông tin bổ sung để theo dõi
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    
    # Thời hạn hiệu lực
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Quan hệ ngược lại với User
    user = relationship("User", lazy="selectin")