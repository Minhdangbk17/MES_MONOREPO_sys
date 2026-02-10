from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload

from .models import WarpSizing, SizingChemical, SizingRecipe, ReedHeddle, HeddleAdjustment
from .schemas import WarpSizingCreate, ReedHeddleCreate
# Trong technical_service.py cần chắc chắn có:

class TechnicalService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def update_sizing_process(self, design_id: UUID, data: WarpSizingCreate):
        # 1. Lấy hoặc Tạo Header (WarpSizing)
        stmt = select(WarpSizing).where(WarpSizing.design_id == design_id)
        result = await self.db.execute(stmt)
        sizing = result.scalar_one_or_none()

        if not sizing:
            sizing = WarpSizing(design_id=design_id)
            self.db.add(sizing)
        
        # Update Header fields
        sizing.fabric_width = data.fabric_width
        sizing.water_volume = data.water_volume
        sizing.heating_method = data.heating_method
        sizing.concentration = data.concentration
        
        await self.db.flush() # Để lấy sizing.id

        # 2. Xử lý Chemicals (Nested List)
        # Xóa cũ -> Thêm mới (Strategy đơn giản hóa)
        await self.db.execute(delete(SizingChemical).where(SizingChemical.sizing_id == sizing.id))
        for chem in data.chemicals:
            self.db.add(SizingChemical(
                sizing_id=sizing.id,
                name=chem.name,
                norm=chem.norm,
                note=chem.note
            ))

        # 3. Xử lý Recipes (Nested List)
        await self.db.execute(delete(SizingRecipe).where(SizingRecipe.sizing_id == sizing.id))
        for recipe in data.recipes:
            self.db.add(SizingRecipe(
                sizing_id=sizing.id,
                name=recipe.name,
                qty=recipe.qty,
                note=recipe.note
            ))
            
        return sizing

    async def update_reed_heddle(self, design_id: UUID, data: ReedHeddleCreate):
        # Tương tự như Sizing
        stmt = select(ReedHeddle).where(ReedHeddle.design_id == design_id)
        result = await self.db.execute(stmt)
        rh = result.scalar_one_or_none()

        if not rh:
            rh = ReedHeddle(design_id=design_id)
            self.db.add(rh)

        # Update fields
        rh.reed_count_cm = data.reed_count_cm
        rh.reed_count_inch = data.reed_count_inch
        rh.reed_width = data.reed_width
        rh.weave_type = data.weave_type
        rh.base_threading = data.base_threading
        rh.edge_threading = data.edge_threading
        rh.num_frames = data.num_frames
        rh.image_path = data.image_path
        
        await self.db.flush()

        # Update Adjustments (Nested)
        await self.db.execute(delete(HeddleAdjustment).where(HeddleAdjustment.reed_heddle_id == rh.id))
        for adj in data.adjustments:
            self.db.add(HeddleAdjustment(
                reed_heddle_id=rh.id,
                content=adj.content
            ))
            
        return rh