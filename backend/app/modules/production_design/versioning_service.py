# app/modules/production_design/versioning_service.py
import logging
from uuid import UUID
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from .models import (
    ProductionDesign, DesignStatus, 
    WarpSizing, ReedHeddle
)

# Logger cho Event Bus
logger = logging.getLogger("event.dispatcher")

class VersioningService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # --- HỆ THỐNG THẦN KINH (Event Emitter) ---
    async def _notify_event(
        self, 
        event_name: str, 
        design_id: UUID, 
        payload: Optional[Dict[str, Any]] = None
    ):
        """
        Phát tín hiệu sự kiện ra hệ thống (Redis/Log).
        """
        user_id = self.db.info.get("user_id", "system")
        request_id = self.db.info.get("request_id", None)

        event_data = {
            "event": event_name, # VD: DESIGN_VERSION_CREATED
            "timestamp": datetime.utcnow().isoformat(),
            "actor": {
                "user_id": str(user_id),
                "request_id": request_id
            },
            "target": {
                "model": "production_design",
                "id": str(design_id)
            },
            "payload": payload or {}
        }

        # TODO: Thay thế bằng Redis Publish
        logger.info(f"⚡ [EVENT DISPATCH] {event_data['event']} -> New Version ID: {design_id}")

    # --- LOGIC NGHIỆP VỤ ---

    async def create_new_version(self, source_design_id: UUID, user_id: str) -> ProductionDesign:
        """
        Tạo phiên bản mới (Version Up): v1 -> v2.
        Archive bản cũ.
        Logic copy dữ liệu được ủy quyền hoàn toàn cho Model.
        """
        # 1. Load Source Design với toàn bộ quan hệ (Eager Loading)
        # Bắt buộc phải load hết để hàm clone() trong Model có dữ liệu để copy
        stmt = select(ProductionDesign).options(
            selectinload(ProductionDesign.warp_yarns),
            selectinload(ProductionDesign.weft_yarns),
            selectinload(ProductionDesign.warp_setups),
            # Load nested relationships cho Technical
            selectinload(ProductionDesign.warp_sizing).selectinload(WarpSizing.chemicals),
            selectinload(ProductionDesign.warp_sizing).selectinload(WarpSizing.recipes),
            selectinload(ProductionDesign.reed_heddle).selectinload(ReedHeddle.adjustments),
            selectinload(ProductionDesign.utilities),
            # Load Quality
            selectinload(ProductionDesign.raw_fabric),
            selectinload(ProductionDesign.finished_fabric),
        ).where(ProductionDesign.id == source_design_id)
        
        result = await self.db.execute(stmt)
        source = result.scalar_one_or_none()
        
        if not source:
            raise ValueError("Không tìm thấy thiết kế gốc để tạo phiên bản mới.")

        # 2. Domain Logic: Archive bản cũ
        # (Có thể chuyển logic này vào Model nếu muốn clean hơn nữa, nhưng để ở Service cũng chấp nhận được)
        source.status = DesignStatus.ARCHIVED
        self.db.add(source)

        # 3. Domain Logic: Sinh sản phiên bản mới (Tế bào tự phân chia)
        # Hàm này (từ Step 3) sẽ tự động Deep Copy dựa trên Introspection
        new_design = source.create_new_version(user_id=user_id)
        
        # 4. Persistence
        self.db.add(new_design)
        await self.db.commit() 
        # Refresh để lấy ID và các field được DB generate
        await self.db.refresh(new_design)

        # 5. Phát tín hiệu sự sống: DESIGN_VERSION_CREATED
        await self._notify_event(
            "DESIGN_VERSION_CREATED", 
            new_design.id, 
            payload={
                "source_version": source.version,
                "new_version": new_design.version,
                "source_id": str(source.id)
            }
        )

        logger.info(f"✅ Version created: {source.design_number} v{source.version} -> v{new_design.version}")
        
        return new_design