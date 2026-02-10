# app/core/base_service.py
import logging
from typing import Any, Generic, List, Optional, Type, TypeVar, Union, Dict
from uuid import UUID
from datetime import datetime
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# Logger cho hệ thống thần kinh (Sau này có thể thay bằng Redis Pub/Sub)
logger = logging.getLogger("event.dispatcher")

# Định nghĩa các Generic Type
ModelType = TypeVar("ModelType", bound=Any)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)

class BaseService(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        """
        Base Service xử lý các thao tác CRUD cơ bản và phát tín hiệu sự kiện (Event-Driven).
        :param model: SQLAlchemy Model class
        :param db: AsyncSession instance (có chứa context info: user_id, ip...)
        """
        self.model = model
        self.db = db

    # --- HỆ THỐNG THẦN KINH (Internal Event Dispatcher) ---
    async def _notify_event(
        self, 
        action: str, 
        instance: ModelType, 
        payload: Optional[Dict[str, Any]] = None
    ):
        """
        Phương thức này đóng vai trò là "Synapse" - phát tín hiệu ra bên ngoài.
        Sau này chúng ta sẽ hook phương thức này vào Redis hoặc Message Queue.
        """
        # 1. Nhận diện danh tính (Identity): Tên bảng (Table Name)
        model_name = self.model.__tablename__
        
        # 2. Lấy ngữ cảnh (Context): Ai đang thực hiện?
        # self.db.info được populate bởi Middleware/Dependency injection
        user_id = self.db.info.get("user_id", "system")
        request_id = self.db.info.get("request_id", None)

        # 3. Đóng gói tín hiệu (Neurotransmitter Packet)
        event_data = {
            "event": f"{model_name.upper()}_{action}",  # VD: PRODUCTION_DESIGN_UPDATED
            "timestamp": datetime.utcnow().isoformat(),
            "actor": {
                "user_id": str(user_id),
                "request_id": request_id
            },
            "target": {
                "model": model_name,
                "id": str(getattr(instance, "id", None))
            },
            "payload": payload or {}
        }

        # 4. Phát tín hiệu (Hiện tại log ra console, sau này sẽ push vào Redis)
        # TODO: Thay thế dòng này bằng: await redis_client.publish("events", json.dumps(event_data))
        logger.info(f"⚡ [EVENT DISPATCH] {event_data['event']} by {user_id}: {event_data['target']['id']}")
        
        # Ở đây có thể mở rộng để gọi các Observer khác nếu cần thiết
        pass

    # --- CÁC CHỨC NĂNG CRUD CƠ BẢN (Đã được nâng cấp) ---

    async def get(self, id: UUID) -> Optional[ModelType]:
        query = select(self.model).where(self.model.id == id)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_multi(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        query = select(self.model).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def create(self, obj_in: CreateSchemaType) -> ModelType:
        obj_in_data = jsonable_encoder(obj_in)
        db_obj = self.model(**obj_in_data)  # type: ignore
        self.db.add(db_obj)
        await self.db.commit()
        await self.db.refresh(db_obj)
        
        # PHÁT TÍN HIỆU: ENTITY_CREATED
        await self._notify_event("CREATED", db_obj, payload=obj_in_data)
        
        return db_obj

    async def update(
        self,
        db_obj: ModelType,
        obj_in: Union[UpdateSchemaType, Dict[str, Any]]
    ) -> ModelType:
        # 1. Chuẩn bị dữ liệu update
        obj_data = jsonable_encoder(db_obj)
        
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)

        # 2. Thực hiện update vào model
        # Tối ưu hóa: Chỉ lặp qua các field cần update thay vì lặp toàn bộ model cũ
        changed_fields = {}
        for field, value in update_data.items():
            if hasattr(db_obj, field) and getattr(db_obj, field) != value:
                setattr(db_obj, field, value)
                changed_fields[field] = value

        self.db.add(db_obj)
        await self.db.commit()
        await self.db.refresh(db_obj)
        
        # PHÁT TÍN HIỆU: ENTITY_UPDATED (Chỉ gửi những gì đã thay đổi)
        if changed_fields:
            await self._notify_event("UPDATED", db_obj, payload={"changes": changed_fields})
            
        return db_obj

    async def delete(self, id: UUID) -> Optional[ModelType]:
        obj = await self.get(id)
        if obj:
            await self.db.delete(obj)
            await self.db.commit()
            
            # PHÁT TÍN HIỆU: ENTITY_DELETED
            await self._notify_event("DELETED", obj)
            
        return obj