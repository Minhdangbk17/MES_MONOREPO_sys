# app/socket_manager.py
import json
import logging
import asyncio
import uuid
from typing import List, Dict, Optional
from fastapi import WebSocket
from redis.asyncio import Redis

# FIX: Import settings để đảm bảo dùng chung cấu hình với BOMService
from app.core.config import settings 
# Import Session để thực hiện phản xạ (Reflex)
from app.core.database import SessionLocal

logger = logging.getLogger("socket.manager")

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.redis: Optional[Redis] = None
        self.pubsub = None
        self.listener_task: Optional[asyncio.Task] = None # Giữ reference task để cancel khi shutdown

    async def connect_redis(self):
        """
        Khởi tạo kết nối đến Hệ thần kinh (Redis Pub/Sub)
        """
        try:
            # FIX: Lấy URL chuẩn từ settings (đồng bộ logic với bom_service)
            # Ưu tiên biến môi trường REDIS_URL, nếu không có thì build từ Host/Port
            redis_url = getattr(settings, "REDIS_URL", None)
            if not redis_url:
                redis_host = getattr(settings, "REDIS_HOST", "localhost")
                redis_port = getattr(settings, "REDIS_PORT", 6379)
                redis_url = f"redis://{redis_host}:{redis_port}/0"

            self.redis = Redis.from_url(redis_url, decode_responses=True)
            self.pubsub = self.redis.pubsub()
            
            # Đăng ký kênh lắng nghe
            await self.pubsub.subscribe("mes_system_events")
            
            # Tạo task chạy ngầm và giữ reference
            self.listener_task = asyncio.create_task(self.redis_listener())
            logger.info(f"👂 [SOCKET] Connected to Nervous System via {redis_url}")
            
        except Exception as e:
            logger.error(f"❌ [SOCKET] Failed to connect to Redis: {e}")

    async def close_redis(self):
        """
        Dọn dẹp kết nối khi tắt server
        """
        if self.listener_task:
            self.listener_task.cancel()
            try:
                await self.listener_task
            except asyncio.CancelledError:
                pass
                
        if self.redis:
            await self.redis.close()

    async def redis_listener(self):
        """
        Đôi tai của hệ thống: Luôn lắng nghe mọi tín hiệu thần kinh.
        """
        try:
            logger.info("👂 [LISTENER] Start listening for events...")
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    raw_data = message["data"]
                    # Log nhẹ để debug xem có nhận được tin không
                    # logger.debug(f"📨 [LISTENER] Received signal: {raw_data[:100]}...") 
                    
                    # Xử lý song song để không chặn luồng nghe tiếp theo
                    asyncio.create_task(self._process_signal(raw_data))
        except asyncio.CancelledError:
            logger.info("🛑 [LISTENER] Redis listener stopped.")
        except Exception as e:
            logger.error(f"⚠️ [SOCKET] Redis listener error: {e}")

    async def _process_signal(self, raw_data: str):
        """
        Bộ xử lý trung tâm: Phân loại tín hiệu để Phản xạ hoặc Thông báo.
        """
        try:
            event_data = json.loads(raw_data)
            event_name = event_data.get("event")
            target = event_data.get("target", {})
            design_id = target.get("id")

            # --- 1. INTERNAL REFLEX (Phản xạ thần kinh - Tính toán) ---
            # Đây là nơi hệ thống tự động tính toán khi có sự thay đổi BOM
            if event_name in ["BOM_WARP_UPDATED", "BOM_WEFT_UPDATED"] and design_id:
                await self._trigger_calculation(design_id, event_name)

            # --- 2. BROADCAST (Gửi Socket ra bên ngoài) ---
            if design_id:
                await self.broadcast_to_room(str(design_id), event_data)
                
        except json.JSONDecodeError:
            logger.warning("Ignored non-JSON message from Redis")
        except Exception as e:
            logger.error(f"Error processing signal: {e}")

    async def _trigger_calculation(self, design_id: str, event_name: str):
        """
        Hàm phản xạ: Tự động gọi Service tính toán.
        """
        logger.info(f"🧠 [REFLEX] Detected {event_name}. Triggering calculation for {design_id}...")
        try:
            # Mở một Session database riêng biệt (ngắn hạn)
            async with SessionLocal() as db:
                # Import lazy để tránh circular import (Rất quan trọng)
                from app.modules.production_design.bom_service import BOMService
                bom_service = BOMService(db)
                
                # Thực hiện logic nghiệp vụ
                if event_name == "BOM_WARP_UPDATED":
                    await bom_service.calculate_total_warp_weight(uuid.UUID(design_id))
                # Future: Thêm logic cho Weft calculation...
                
        except Exception as e:
            logger.error(f"❌ [REFLEX ERROR] Failed to calculate: {e}")

    # =========================================================================
    # WEBSOCKET CONNECTION MANAGEMENT
    # =========================================================================

    async def connect(self, websocket: WebSocket, room_id: str):
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append(websocket)
        logger.info(f"🔌 Client connected to room: {room_id}")

    def disconnect(self, websocket: WebSocket, room_id: str):
        if room_id in self.active_connections:
            if websocket in self.active_connections[room_id]:
                self.active_connections[room_id].remove(websocket)
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]

    async def broadcast_to_room(self, room_id: str, message: dict):
        if room_id in self.active_connections:
            # Copy list để tránh lỗi "dictionary changed size during iteration" nếu có client disconnect giữa chừng
            for connection in list(self.active_connections[room_id]):
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.warning(f"Failed to send to socket, disconnecting client: {e}")
                    self.disconnect(connection, room_id)

manager = ConnectionManager()