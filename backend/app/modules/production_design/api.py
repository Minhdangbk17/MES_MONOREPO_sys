import uuid
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, Body, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

# Import Core
from app.core.database import get_db
# Đảm bảo đường dẫn import chính xác tới hàm security của bạn
try:
    from app.core.security import get_current_user
except ImportError:
    from app.modules.auth.dependencies import get_current_user

# Import Socket Manager (Hệ thống loa phát thanh)
from app.core.socket_manager import manager

# Import Module Components
from .services import ProductionDesignService
from .schemas import (
    ProductionDesignCreate, ProductionDesignUpdate, ProductionDesignDetail,
    WarpYarnCreate, WeftYarnCreate, WarpSetupCreate,
    WarpSizingCreate, ReedHeddleCreate,
    RawFabricCreate, FinishedFabricCreate,
    ProductionDesignBase
)

router = APIRouter()

# --- DEPENDENCY INJECTION ---

async def get_service(db: AsyncSession = Depends(get_db)) -> ProductionDesignService:
    return ProductionDesignService(db)

async def get_current_user_id(current_user: Any = Depends(get_current_user)) -> str:
    """
    Helper để lấy ID user an toàn từ token.
    """
    if hasattr(current_user, 'id'):
        return str(current_user.id)
    if isinstance(current_user, dict) and 'id' in current_user:
        return str(current_user['id'])
    return str(current_user)

# =============================================================================
# 1. CORE CRUD API
# =============================================================================

@router.post("/", response_model=ProductionDesignDetail, status_code=status.HTTP_201_CREATED)
async def create_design(
    schema: ProductionDesignCreate,
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    """
    Tạo thiết kế mới.
    """
    try:
        return await service.create_design(schema, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[ProductionDesignBase])
async def list_designs(
    skip: int = 0,
    limit: int = 100,
    service: ProductionDesignService = Depends(get_service)
):
    return await service.get_multi(skip=skip, limit=limit)

@router.get("/{design_id}", response_model=ProductionDesignDetail)
async def get_design_detail(
    design_id: uuid.UUID,
    service: ProductionDesignService = Depends(get_service)
):
    design = await service.get_full_detail(design_id)
    if not design:
        raise HTTPException(status_code=404, detail="Không tìm thấy thiết kế")
    return design

@router.patch("/{design_id}", response_model=ProductionDesignDetail)
async def update_design_header(
    design_id: uuid.UUID,
    schema: ProductionDesignUpdate,
    service: ProductionDesignService = Depends(get_service)
):
    design = await service.get(design_id)
    if not design:
        raise HTTPException(status_code=404, detail="Thiết kế không tồn tại")
    return await service.update(design, schema)

@router.delete("/{design_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_design(
    design_id: uuid.UUID,
    service: ProductionDesignService = Depends(get_service)
):
    design = await service.get(design_id)
    if not design:
        raise HTTPException(status_code=404, detail="Thiết kế không tồn tại")
    await service.delete(design_id)
    return None

# =============================================================================
# 2. GRANULAR BOM UPDATES (Hỗ trợ Test Script & Real-time Events)
# =============================================================================

@router.post("/{design_id}/warp-yarns", status_code=status.HTTP_200_OK)
async def update_warp_yarns(
    design_id: uuid.UUID,
    payload: List[WarpYarnCreate],
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    """
    Cập nhật riêng Sợi Dọc (Endpoint cho Test Script).
    """
    try:
        await service.update_bom_structure(
            design_id=design_id,
            warp_data=payload,
            weft_data=None,
            setup_data=None,
            user_id=user_id
        )
        return {"message": "Cập nhật sợi dọc thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{design_id}/weft-yarns", status_code=status.HTTP_200_OK)
async def update_weft_yarns(
    design_id: uuid.UUID,
    payload: List[WeftYarnCreate],
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    try:
        await service.update_bom_structure(
            design_id=design_id,
            warp_data=None,
            weft_data=payload,
            setup_data=None,
            user_id=user_id
        )
        return {"message": "Cập nhật sợi ngang thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{design_id}/warp-setups", status_code=status.HTTP_200_OK)
async def update_warp_setups(
    design_id: uuid.UUID,
    payload: List[WarpSetupCreate],
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    try:
        await service.update_bom_structure(
            design_id=design_id,
            warp_data=None,
            weft_data=None,
            setup_data=payload,
            user_id=user_id
        )
        return {"message": "Cập nhật mắc sợi thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# =============================================================================
# 3. BULK UPDATES (Logic cũ - Giữ lại cho Frontend Form lớn)
# =============================================================================

@router.put("/{design_id}/bom", status_code=status.HTTP_200_OK)
async def update_bom_structure(
    design_id: uuid.UUID,
    warp_yarns: List[WarpYarnCreate] = Body(None),
    weft_yarns: List[WeftYarnCreate] = Body(None),
    warp_setups: List[WarpSetupCreate] = Body(None),
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    try:
        await service.update_bom_structure(
            design_id=design_id,
            warp_data=warp_yarns,
            weft_data=weft_yarns,
            setup_data=warp_setups,
            user_id=user_id
        )
        return {"message": "Cập nhật BOM tổng thể thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{design_id}/technical", status_code=status.HTTP_200_OK)
async def update_technical_specs(
    design_id: uuid.UUID,
    sizing: Optional[WarpSizingCreate] = Body(None),
    reed_heddle: Optional[ReedHeddleCreate] = Body(None),
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    try:
        await service.update_technical_specs(
            design_id=design_id,
            sizing_data=sizing,
            reed_data=reed_heddle,
            user_id=user_id
        )
        return {"message": "Cập nhật thông số kỹ thuật thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{design_id}/quality", status_code=status.HTTP_200_OK)
async def update_quality_specs(
    design_id: uuid.UUID,
    raw_fabric: Optional[RawFabricCreate] = Body(None),
    finished_fabric: Optional[FinishedFabricCreate] = Body(None),
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    try:
        await service.update_quality_specs(
            design_id=design_id,
            raw_fabric_data=raw_fabric,
            finished_fabric_data=finished_fabric,
            user_id=user_id
        )
        return {"message": "Cập nhật thông số chất lượng thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# =============================================================================
# 4. VERSIONING & CLONING (Tiến hóa)
# =============================================================================

@router.post("/{design_id}/versions", response_model=ProductionDesignDetail, status_code=status.HTTP_201_CREATED)
async def create_new_version(
    design_id: uuid.UUID,
    service: ProductionDesignService = Depends(get_service),
    user_id: str = Depends(get_current_user_id)
):
    """
    Tạo phiên bản mới (Versioning).
    Url 'versions' (số nhiều) để khớp với Test Script.
    """
    try:
        return await service.create_new_version(design_id, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# =============================================================================
# 5. REAL-TIME CHANNELS (WebSocket)
# =============================================================================

@router.websocket("/ws/{design_id}")
async def websocket_endpoint(websocket: WebSocket, design_id: uuid.UUID):
    """
    Kênh giao tiếp thời gian thực cho từng Design.
    URL: ws://localhost:8000/api/v1/production-designs/ws/{design_id}
    """
    # Kết nối Socket (không yêu cầu Auth chặt chẽ tại đây để đơn giản hóa việc test, 
    # nhưng trong production nên validate token qua query param hoặc header)
    await manager.connect(websocket, str(design_id))
    try:
        while True:
            # Giữ kết nối mở để nhận tin nhắn từ client (nếu có)
            # Hoặc chỉ cần chờ đợi để server push dữ liệu xuống
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, str(design_id))