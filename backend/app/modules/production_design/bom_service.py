# app/modules/production_design/bom_service.py
import logging
import json # <--- Import JSON
from uuid import UUID
from typing import List, Optional, Dict, Any
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from sqlalchemy.orm import selectinload
from redis.asyncio import Redis # <--- Import Redis Driver

from app.core.config import settings # <--- Import settings để lấy cấu hình Redis

from .models import WarpYarn, WeftYarn, WarpSetup, RawFabric
from .schemas import WarpYarnCreate, WeftYarnCreate, WarpSetupCreate

# Logger cho Event Bus
logger = logging.getLogger("event.dispatcher")

class BOMService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # =========================================================================
    # 1. HỆ THỐNG THẦN KINH (Event Emitter - Đã kết nối Redis)
    # =========================================================================
    
    async def _notify_event(
        self, 
        event_name: str, 
        design_id: UUID, 
        payload: Optional[Dict[str, Any]] = None
    ):
        """
        Phát tín hiệu thay đổi BOM ra hệ thống qua Redis Pub/Sub.
        """
        user_id = self.db.info.get("user_id", "system")
        request_id = self.db.info.get("request_id", None)

        event_data = {
            "event": event_name, # VD: BOM_WARP_UPDATED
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

        # --- FIX: THỰC SỰ GỬI TIN NHẮN VÀO REDIS ---
        try:
            # Lấy URL Redis từ settings
            # Sử dụng thuộc tính computed REDIS_URL nếu có, hoặc tự tạo chuỗi kết nối
            redis_url = getattr(settings, "REDIS_URL", f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/0")
            
            # Tạo kết nối ngắn hạn tới Redis
            async with Redis.from_url(redis_url) as redis_client:
                # Publish vào kênh chung của hệ thống "mes_system_events"
                # Kênh này phải khớp với kênh mà SocketManager đang lắng nghe
                await redis_client.publish("mes_system_events", json.dumps(event_data))
                
            logger.info(f"⚡ [EVENT EMITTED] {event_name} -> Redis Channel 'mes_system_events'")
        except Exception as e:
            # Log lỗi nhưng không chặn luồng chính (Fire-and-forget)
            logger.error(f"❌ [EVENT ERROR] Failed to publish to Redis: {e}")

    # =========================================================================
    # 2. CÁC HÀM CẬP NHẬT (UPSERT)
    # =========================================================================

    async def upsert_warp_yarns(self, design_id: UUID, yarns_data: List[WarpYarnCreate]):
        """
        Xử lý thêm/sửa/xóa sợi dọc.
        """
        # 1. Xóa dữ liệu cũ (Replace Strategy)
        await self.db.execute(delete(WarpYarn).where(WarpYarn.design_id == design_id))
        
        # 2. Insert dữ liệu mới
        new_yarns = []
        for item in yarns_data:
            yarn = WarpYarn(
                design_id=design_id,
                yarn_type=item.yarn_type,
                yarn_count=item.yarn_count,
                weight=item.weight,
                image_path=item.image_path
            )
            self.db.add(yarn)
            new_yarns.append(yarn)
        
        # 3. Commit Transaction
        await self.db.commit() 
        
        # 4. PHÁT TÍN HIỆU: BOM_WARP_UPDATED
        await self._notify_event("BOM_WARP_UPDATED", design_id, payload={"count": len(new_yarns)})
        
        return new_yarns

    async def upsert_weft_yarns(self, design_id: UUID, yarns_data: List[WeftYarnCreate]):
        await self.db.execute(delete(WeftYarn).where(WeftYarn.design_id == design_id))
        
        new_yarns = []
        for item in yarns_data:
            yarn = WeftYarn(
                design_id=design_id,
                yarn_type=item.yarn_type,
                yarn_count=item.yarn_count,
                rappo=item.rappo,
                weight=item.weight
            )
            self.db.add(yarn)
            new_yarns.append(yarn)
            
        await self.db.commit()
        
        # PHÁT TÍN HIỆU
        await self._notify_event("BOM_WEFT_UPDATED", design_id, payload={"count": len(new_yarns)})
        
        return new_yarns

    async def upsert_warp_setups(self, design_id: UUID, setups_data: List[WarpSetupCreate]):
        await self.db.execute(delete(WarpSetup).where(WarpSetup.design_id == design_id))
        
        for item in setups_data:
            setup = WarpSetup(
                design_id=design_id,
                material=item.material,
                yarn_count=item.yarn_count,
                total_yarns=item.total_yarns,
                rappo=item.rappo,
                image_path=item.image_path
            )
            self.db.add(setup)
            
        await self.db.commit()
        
        # PHÁT TÍN HIỆU
        await self._notify_event("BOM_SETUP_UPDATED", design_id)

        return True

    # =========================================================================
    # 3. LOGIC TÍNH TOÁN (REACTION LOGIC)
    # =========================================================================

    async def calculate_total_warp_weight(self, design_id: UUID):
        """
        Tính tổng trọng lượng sợi dọc và update vào bảng RawFabric.
        Được gọi bởi Event Listener (SocketManager) khi nhận được sự kiện BOM_WARP_UPDATED.
        """
        logger.info(f"🧮 [CALCULATION] Calculating warp weight for {design_id}")
        
        # 1. Tính toán từ dữ liệu WarpYarn
        # Lấy cả Sum(Weight) và Count(Sợi)
        stmt = select(
            func.sum(WarpYarn.weight),
            func.count(WarpYarn.id)
        ).where(WarpYarn.design_id == design_id)
        
        result = await self.db.execute(stmt)
        total_weight, total_count = result.one()
        
        total_weight = total_weight or 0.0
        total_count = total_count or 0

        # 2. Tìm bản ghi RawFabric hiện tại
        fabric_stmt = select(RawFabric).where(RawFabric.design_id == design_id)
        fabric_res = await self.db.execute(fabric_stmt)
        raw_fabric = fabric_res.scalar_one_or_none()

        if raw_fabric:
            # Trường hợp 1: Đã tồn tại -> Update
            raw_fabric.weight_gsm = total_weight
            raw_fabric.total_warp_yarns = total_count
            self.db.add(raw_fabric)
            logger.info(f"✅ [CALCULATION] Updated RawFabric: Weight={total_weight}, Count={total_count}")
        else:
            # Trường hợp 2: Chưa tồn tại -> TỰ ĐỘNG SINH TRƯỞNG (Create)
            logger.info(f"🌱 [CALCULATION] RawFabric missing. Auto-creating for Design {design_id}...")
            raw_fabric = RawFabric(
                design_id=design_id,
                weight_gsm=total_weight,
                total_warp_yarns=total_count,
                # Các giá trị mặc định bắt buộc (do model không nullable)
                width=0.0,
                density_warp_cm=0.0,
                density_weft_cm=0.0,
                shrinkage_warp=0.0,
                shrinkage_weft=0.0
            )
            self.db.add(raw_fabric)

        # 3. Commit thay đổi
        await self.db.commit()