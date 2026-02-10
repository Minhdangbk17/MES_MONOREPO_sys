# app/modules/production_design/models.py
import uuid
import enum
import logging
from datetime import datetime
from typing import List, Optional, Any, Dict
from sqlalchemy import (
    Column, String, Integer, Float, ForeignKey, DateTime, 
    Enum, JSON, Text, Boolean, inspect
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
import uuid6

# Giả định Base được import từ core
from app.core.database import Base 

logger = logging.getLogger(__name__)

# --- Enums ---
class DesignStatus(str, enum.Enum):
    DRAFT = "draft"         # Nháp
    PENDING = "pending"     # Chờ duyệt
    APPROVED = "approved"   # Đã duyệt (Ban hành)
    ARCHIVED = "archived"   # Lưu trữ (Phiên bản cũ)

# --- Mixin cho khả năng tự nhân bản ---
class CloneableMixin:
    """
    Mixin cung cấp khả năng tự sao chép (Deep Copy) cho SQLAlchemy Models.
    Sử dụng Introspection để tự động phát hiện các cột và quan hệ.
    """
    def clone(self, deep_clone_relations: List[str] = None, **kwargs) -> "Base":
        """
        Tạo một bản sao của instance hiện tại (không bao gồm ID và các trường audit).
        :param deep_clone_relations: Danh sách tên các relationship cần clone theo (đệ quy).
        :param kwargs: Các giá trị muốn ghi đè lên bản sao mới (VD: version, status).
        """
        mapper = inspect(self.__class__)
        new_obj = self.__class__()

        # 1. Clone các cột dữ liệu (Columns)
        for column in mapper.columns:
            # Bỏ qua các cột định danh và audit
            if column.name in {"id", "created_at", "updated_at", "created_by"}:
                continue
            
            # Nếu cột có trong kwargs (ghi đè), dùng giá trị đó
            if column.name in kwargs:
                setattr(new_obj, column.name, kwargs[column.name])
            else:
                # Copy giá trị từ bản gốc
                setattr(new_obj, column.name, getattr(self, column.name))

        # 2. Clone các quan hệ con (Relationships) - Đệ quy
        if deep_clone_relations:
            for relation_name in deep_clone_relations:
                if relation_name not in mapper.relationships:
                    logger.warning(f"Relation '{relation_name}' not found in {self.__tablename__}")
                    continue

                relation_val = getattr(self, relation_name)
                
                if relation_val is None:
                    continue

                # Xử lý quan hệ 1-N (List)
                if isinstance(relation_val, list):
                    cloned_children = []
                    for child in relation_val:
                        if hasattr(child, 'clone'):
                            # Gọi đệ quy clone() của con (nếu con cũng là Cloneable)
                            # Lưu ý: Con không cần clone deep tiếp trừ khi cần thiết kế phức tạp hơn
                            cloned_children.append(child.clone()) 
                        else:
                            # Fallback cho model thường: Copy dict
                            # (Ở đây ta giả định các con đều kế thừa CloneableMixin hoặc logic đơn giản)
                            pass 
                    setattr(new_obj, relation_name, cloned_children)
                
                # Xử lý quan hệ 1-1 (Scalar)
                else:
                    if hasattr(relation_val, 'clone'):
                        setattr(new_obj, relation_name, relation_val.clone())

        return new_obj

# --- Root Model ---
class ProductionDesign(Base, CloneableMixin):
    __tablename__ = "production_designs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_number: Mapped[str] = mapped_column(String(50), index=True, nullable=False) # Mã thiết kế (Group ID)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[DesignStatus] = mapped_column(Enum(DesignStatus), default=DesignStatus.DRAFT)
    
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Metadata & Files
    files: Mapped[dict] = mapped_column(JSONB, default={}, nullable=True) 
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(String, nullable=True) 

    # --- Relationships ---
    # BOM
    warp_yarns: Mapped[List["WarpYarn"]] = relationship(back_populates="design", cascade="all, delete-orphan")
    weft_yarns: Mapped[List["WeftYarn"]] = relationship(back_populates="design", cascade="all, delete-orphan")
    warp_setups: Mapped[List["WarpSetup"]] = relationship(back_populates="design", cascade="all, delete-orphan")
    
    # Technical
    warp_sizing: Mapped[Optional["WarpSizing"]] = relationship(back_populates="design", uselist=False, cascade="all, delete-orphan")
    reed_heddle: Mapped[Optional["ReedHeddle"]] = relationship(back_populates="design", uselist=False, cascade="all, delete-orphan")
    utilities: Mapped[Optional["UtilityConsumption"]] = relationship(back_populates="design", uselist=False, cascade="all, delete-orphan")
    
    # Quality
    raw_fabric: Mapped[Optional["RawFabric"]] = relationship(back_populates="design", uselist=False, cascade="all, delete-orphan")
    finished_fabric: Mapped[Optional["FinishedFabric"]] = relationship(back_populates="design", uselist=False, cascade="all, delete-orphan")

    def create_new_version(self, user_id: str) -> "ProductionDesign":
        """
        Domain Logic: Tạo phiên bản mới từ bản hiện tại.
        Sử dụng cơ chế Introspection của Mixin để copy toàn bộ cấu trúc.
        """
        # Danh sách các quan hệ cần copy sang version mới
        relations_to_clone = [
            "warp_yarns", "weft_yarns", "warp_setups",
            "warp_sizing", "reed_heddle", "utilities",
            "raw_fabric", "finished_fabric"
        ]
        
        # Gọi hàm clone từ Mixin
        new_design = self.clone(
            deep_clone_relations=relations_to_clone,
            # Các giá trị cần override
            version=self.version + 1,
            status=DesignStatus.DRAFT,
            created_by=user_id,
            created_at=func.now(),
            updated_at=None
        )
        
        return new_design

# --- Child Models: BOM ---

class WarpYarn(Base, CloneableMixin):
    __tablename__ = "pd_warp_yarns"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"))
    
    yarn_type: Mapped[str] = mapped_column(String(100))
    yarn_count: Mapped[str] = mapped_column(String(50)) 
    weight: Mapped[float] = mapped_column(Float, default=0.0) 
    image_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="warp_yarns")

class WeftYarn(Base, CloneableMixin):
    __tablename__ = "pd_weft_yarns"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"))
    
    yarn_type: Mapped[str] = mapped_column(String(100))
    yarn_count: Mapped[str] = mapped_column(String(50))
    rappo: Mapped[Optional[str]] = mapped_column(String(50))
    weight: Mapped[float] = mapped_column(Float, default=0.0)
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="weft_yarns")

class WarpSetup(Base, CloneableMixin): 
    __tablename__ = "pd_warp_setups"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"))
    
    material: Mapped[str] = mapped_column(String(100))
    yarn_count: Mapped[str] = mapped_column(String(50))
    total_yarns: Mapped[int] = mapped_column(Integer, default=0)
    rappo: Mapped[Optional[str]] = mapped_column(String(50))
    image_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="warp_setups")

# --- Child Models: Technical ---

class WarpSizing(Base, CloneableMixin):
    __tablename__ = "pd_warp_sizings"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"), unique=True)
    
    fabric_width: Mapped[float] = mapped_column(Float, default=0.0)
    water_volume: Mapped[float] = mapped_column(Float, default=0.0) 
    heating_method: Mapped[Optional[str]] = mapped_column(String(100))
    concentration: Mapped[float] = mapped_column(Float, default=0.0) 
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="warp_sizing")
    # Sub-children need deep cloning too
    chemicals: Mapped[List["SizingChemical"]] = relationship(back_populates="sizing", cascade="all, delete-orphan")
    recipes: Mapped[List["SizingRecipe"]] = relationship(back_populates="sizing", cascade="all, delete-orphan")

    def clone(self, deep_clone_relations=None, **kwargs):
        # Override clone để xử lý các con cấp 2 (Chemicals, Recipes)
        relations = ["chemicals", "recipes"]
        return super().clone(deep_clone_relations=relations, **kwargs)

class SizingChemical(Base, CloneableMixin):
    __tablename__ = "pd_sizing_chemicals"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    sizing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pd_warp_sizings.id", ondelete="CASCADE"))
    
    name: Mapped[str] = mapped_column(String(150))
    norm: Mapped[float] = mapped_column(Float, default=0.0) 
    note: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    sizing: Mapped["WarpSizing"] = relationship(back_populates="chemicals")

class SizingRecipe(Base, CloneableMixin):
    __tablename__ = "pd_sizing_recipes"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    sizing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pd_warp_sizings.id", ondelete="CASCADE"))
    
    name: Mapped[str] = mapped_column(String(150)) 
    qty: Mapped[float] = mapped_column(Float, default=0.0) 
    note: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    sizing: Mapped["WarpSizing"] = relationship(back_populates="recipes")

class ReedHeddle(Base, CloneableMixin): 
    __tablename__ = "pd_reed_heddles"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"), unique=True)
    
    reed_count_cm: Mapped[float] = mapped_column(Float)
    reed_count_inch: Mapped[float] = mapped_column(Float)
    reed_width: Mapped[float] = mapped_column(Float)
    weave_type: Mapped[str] = mapped_column(String(100))
    base_threading: Mapped[Optional[str]] = mapped_column(String)
    edge_threading: Mapped[Optional[str]] = mapped_column(String)
    num_frames: Mapped[int] = mapped_column(Integer, default=0)
    image_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="reed_heddle")
    adjustments: Mapped[List["HeddleAdjustment"]] = relationship(back_populates="reed_heddle", cascade="all, delete-orphan")

    def clone(self, deep_clone_relations=None, **kwargs):
        return super().clone(deep_clone_relations=["adjustments"], **kwargs)

class HeddleAdjustment(Base, CloneableMixin):
    __tablename__ = "pd_heddle_adjustments"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    reed_heddle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pd_reed_heddles.id", ondelete="CASCADE"))
    
    content: Mapped[str] = mapped_column(Text) 
    
    reed_heddle: Mapped["ReedHeddle"] = relationship(back_populates="adjustments")

class UtilityConsumption(Base, CloneableMixin): 
    __tablename__ = "pd_utilities"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"), unique=True)
    
    technology_desc: Mapped[Optional[str]] = mapped_column(Text)
    compressed_air: Mapped[float] = mapped_column(Float, default=0.0)
    air_conditioning: Mapped[float] = mapped_column(Float, default=0.0)
    water: Mapped[float] = mapped_column(Float, default=0.0)
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="utilities")

# --- Child Models: Quality ---

class RawFabric(Base, CloneableMixin): 
    __tablename__ = "pd_raw_fabrics"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"), unique=True)
    
    total_warp_yarns: Mapped[int] = mapped_column(Integer)
    width: Mapped[float] = mapped_column(Float) 
    density_warp_cm: Mapped[float] = mapped_column(Float)
    density_weft_cm: Mapped[float] = mapped_column(Float)
    shrinkage_warp: Mapped[float] = mapped_column(Float) 
    shrinkage_weft: Mapped[float] = mapped_column(Float) 
    weight_gsm: Mapped[float] = mapped_column(Float) 
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="raw_fabric")

class FinishedFabric(Base, CloneableMixin): 
    __tablename__ = "pd_finished_fabrics"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7)
    design_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_designs.id", ondelete="CASCADE"), unique=True)
    
    width: Mapped[float] = mapped_column(Float)
    weight_gsm: Mapped[float] = mapped_column(Float)
    density_warp_cm: Mapped[float] = mapped_column(Float)
    density_weft_cm: Mapped[float] = mapped_column(Float)
    
    design: Mapped["ProductionDesign"] = relationship(back_populates="finished_fabric")