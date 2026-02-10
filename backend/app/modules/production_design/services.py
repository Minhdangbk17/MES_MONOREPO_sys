# app/modules/production_design/services.py
import uuid
import logging
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

# 1. Import Base Service (đã có Event Dispatcher)
from app.core.base_service import BaseService

# 2. Import Models & Schemas
# QUAN TRỌNG: Import đầy đủ các Model con để dùng trong query (selectinload)
from .models import (
    ProductionDesign, DesignStatus,
    WarpSizing, ReedHeddle
)
from .schemas import (
    ProductionDesignCreate, ProductionDesignUpdate,
    WarpYarnCreate, WeftYarnCreate, WarpSetupCreate,
    WarpSizingCreate, ReedHeddleCreate,
    RawFabricCreate, FinishedFabricCreate
)

# 3. Import các Service vệ tinh
from .bom_service import BOMService
from .technical_service import TechnicalService
from .versioning_service import VersioningService

# Logger
logger = logging.getLogger(__name__)

class ProductionDesignService(BaseService[ProductionDesign, ProductionDesignCreate, ProductionDesignUpdate]):
    def __init__(self, db: AsyncSession):
        # Gọi init của cha để setup self.model và self.db
        super().__init__(ProductionDesign, db)
        
        # Inject các service con (Composition Pattern)
        self.bom_service = BOMService(db)
        self.tech_service = TechnicalService(db)
        self.version_service = VersioningService(db)

    # =========================================================================
    # 1. LOGIC TẠO MỚI (FIXED: Transaction Conflict & MissingGreenlet)
    # =========================================================================

    async def create_design(self, schema: ProductionDesignCreate, user_id: str) -> ProductionDesign:
        """
        Custom Create: Validate trùng mã + Set mặc định.
        """
        # A. Business Validation
        stmt = select(ProductionDesign).where(
            ProductionDesign.design_number == schema.design_number,
            ProductionDesign.status != DesignStatus.ARCHIVED
        )
        result = await self.db.execute(stmt)
        if result.scalar_one_or_none():
            raise ValueError(f"Mã thiết kế '{schema.design_number}' đã tồn tại.")

        # B. Create Instance
        design = ProductionDesign(
            design_number=schema.design_number,
            item_name=schema.item_name,
            notes=schema.notes,
            files=schema.files or {},
            version=1,
            status=DesignStatus.DRAFT,
            created_by=user_id
        )
        
        # C. Add & Commit
        # Lưu ý: Auth Dependency đã mở transaction, ta chỉ cần add và commit vào đó.
        self.db.add(design)
        await self.db.commit()
        
        # D. Refresh để lấy ID
        await self.db.refresh(design)

        # E. Event Dispatch (Thông báo hệ thống)
        await self._notify_event("CREATED", design, payload={
            "design_number": design.design_number,
            "created_by": user_id
        })

        # F. [QUAN TRỌNG] Reload lại object với Eager Loading
        # Trả về đối tượng đầy đủ quan hệ để tránh lỗi MissingGreenlet khi Pydantic serialize
        return await self.get_full_detail(design.id)

    # =========================================================================
    # 2. LOGIC LẤY CHI TIẾT (FIXED: AttributeError)
    # =========================================================================

    async def get_full_detail(self, design_id: uuid.UUID) -> Optional[ProductionDesign]:
        """
        Override lại hàm get của Base để load luôn các bảng con (BOM, Tech...).
        """
        # Sử dụng selectinload để tối ưu performance cho Async
        stmt = select(ProductionDesign).options(
            # Load BOM
            selectinload(ProductionDesign.warp_yarns),
            selectinload(ProductionDesign.weft_yarns),
            selectinload(ProductionDesign.warp_setups),
            
            # Load Technical Specs (Nested Loading)
            # FIX: Sử dụng trực tiếp class Model (WarpSizing, ReedHeddle) đã import
            selectinload(ProductionDesign.warp_sizing).selectinload(WarpSizing.chemicals),
            selectinload(ProductionDesign.warp_sizing).selectinload(WarpSizing.recipes),
            selectinload(ProductionDesign.reed_heddle).selectinload(ReedHeddle.adjustments),
            
            # Load Utilities & Quality
            selectinload(ProductionDesign.utilities),
            selectinload(ProductionDesign.raw_fabric),
            selectinload(ProductionDesign.finished_fabric),
        ).where(ProductionDesign.id == design_id)

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    # =========================================================================
    # 3. CÁC HÀM ORCHESTRATION (Điều phối Service con)
    # =========================================================================

    async def update_bom_structure(
        self, 
        design_id: uuid.UUID, 
        warp_data: Optional[List[WarpYarnCreate]], 
        weft_data: Optional[List[WeftYarnCreate]], 
        setup_data: Optional[List[WarpSetupCreate]],
        user_id: str
    ):
        """
        Cập nhật BOM (Sợi/Mắc). Ủy quyền cho bom_service.
        """
        await self._ensure_editable(design_id)

        # Service con tự quản lý commit và event
        if warp_data is not None:
            await self.bom_service.upsert_warp_yarns(design_id, warp_data)
            
        if weft_data is not None:
            await self.bom_service.upsert_weft_yarns(design_id, weft_data)
            
        if setup_data is not None:
            await self.bom_service.upsert_warp_setups(design_id, setup_data)

    async def update_technical_specs(
        self,
        design_id: uuid.UUID,
        sizing_data: Optional[WarpSizingCreate],
        reed_data: Optional[ReedHeddleCreate],
        user_id: str
    ):
        """
        Cập nhật Kỹ thuật (Hồ/Go). Ủy quyền cho technical_service.
        """
        await self._ensure_editable(design_id)

        if sizing_data:
            await self.tech_service.update_sizing_process(design_id, sizing_data)
            
        if reed_data:
            await self.tech_service.update_reed_heddle(design_id, reed_data)

    async def create_new_version(self, design_id: uuid.UUID, user_id: str) -> ProductionDesign:
        """
        Tạo Version mới (Deep Copy).
        Ủy quyền hoàn toàn cho version_service.
        """
        await self._ensure_exists(design_id)
        
        # 1. Thực hiện logic nhân bản (Clone)
        new_design = await self.version_service.create_new_version(design_id, user_id)
        
        # 2. [FIX LỖI MISSING GREENLET]
        # Reload lại object với đầy đủ quan hệ (Eager Load) trước khi trả về cho Controller.
        return await self.get_full_detail(new_design.id)

    # =========================================================================
    # 4. HELPER METHODS
    # =========================================================================

    async def _ensure_exists(self, design_id: uuid.UUID) -> ProductionDesign:
        design = await self.get(design_id)
        if not design:
            raise ValueError("Không tìm thấy thiết kế sản xuất.")
        return design

    async def _ensure_editable(self, design_id: uuid.UUID) -> ProductionDesign:
        design = await self._ensure_exists(design_id)
        if design.status == DesignStatus.ARCHIVED:
            raise ValueError("Không thể chỉnh sửa phiên bản đã lưu trữ (Archived).")
        return design