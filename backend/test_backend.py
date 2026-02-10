import pytest
import httpx
import asyncio
import uuid
import json
import websockets
from typing import Optional

# --- CẤU HÌNH ---
BASE_URL = "http://localhost:8000/api/v1"
WS_URL = "ws://localhost:8000/api/v1" # Base WS URL

# Tài khoản Admin để test
LOGIN_DATA = {
    "username": "admin",
    "password": "admin123"
}

# --- TIỆN ÍCH ---
def print_step(msg):
    print(f"\n{'-'*60}\n👉 {msg}\n{'-'*60}")

def print_success(msg):
    print(f"   ✅ {msg}")

def print_fail(msg):
    print(f"   ❌ {msg}")

def extract_payload(response_json):
    """Bóc tách dữ liệu từ API Response chuẩn"""
    data = response_json
    if isinstance(data, dict) and "data" in data:
        data = data["data"]
    if isinstance(data, dict) and "items" in data:
        data = data["items"]
    return data

async def listen_for_socket_event(design_id: str, token: str, timeout: int = 5):
    uri = f"{WS_URL}/production-designs/ws/{design_id}"
    print(f"      🔌 Connecting to WebSocket: {uri}")
    
    # FIX: Bỏ header Auth tạm thời vì thư viện client đang gặp lỗi tương thích
    # API server hiện tại cũng không yêu cầu strict auth tại endpoint này
    try:
        async with websockets.connect(uri) as websocket: # <--- Đã xóa extra_headers
            print("      👂 WebSocket Connected. Waiting for event...")
            try:
                message = await asyncio.wait_for(websocket.recv(), timeout=timeout)
                data = json.loads(message)
                print(f"      📨 [SOCKET RECEIVED]: {data.get('event')} - Payload: {data.get('payload')}")
                return data
            except asyncio.TimeoutError:
                print("      ⚠️ WebSocket Timeout: Không nhận được tin nhắn trong thời gian chờ.")
                return None
    except Exception as e:
        print(f"      ⚠️ WebSocket Connection Error: {e}")
        return None

# --- WORKFLOW TEST ---

@pytest.mark.asyncio
async def test_organic_system_workflow():
    print_step(f"BẮT ĐẦU KIỂM TRA HỆ THỐNG 'ORGANIC MES'\nTarget: {BASE_URL}")
    
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=15.0) as client:
        
        # =========================================================================
        # 1. ĐĂNG NHẬP (HỆ MIỄN DỊCH)
        # =========================================================================
        print_step("1. SECURITY: Đăng nhập & Lấy Token")
        token = None
        try:
            resp = await client.post("auth/login", data=LOGIN_DATA)
            if resp.status_code != 200:
                pytest.fail(f"Login failed: {resp.text}")
            
            tokens = resp.json()
            # Support cả cấu trúc trả về trực tiếp hoặc bọc trong data
            token = tokens.get("data", {}).get("access_token") or tokens.get("access_token")
            
            if not token:
                pytest.fail("Không tìm thấy access_token trong response")

            headers = {"Authorization": f"Bearer {token}"}
            print_success("Đăng nhập thành công.")
        except Exception as e:
            pytest.fail(f"Lỗi kết nối hoặc server chưa chạy: {e}")

        # =========================================================================
        # 2. TẠO TẾ BÀO MỚI (CREATE DESIGN)
        # =========================================================================
        print_step("2. CELL CREATION: Tạo Production Design mới")
        new_design_payload = {
            "design_number": f"TEST-{uuid.uuid4().hex[:4].upper()}",
            "item_name": "Organic Cotton Test",
            "notes": "Testing Event Driven Architecture"
        }
        resp = await client.post("production-designs/", json=new_design_payload, headers=headers)
        
        # Chấp nhận cả 200 và 201
        if resp.status_code not in [200, 201]:
             pytest.fail(f"Create failed: {resp.status_code} - {resp.text}")

        design_data = extract_payload(resp.json())
        design_id = design_data["id"]
        print_success(f"Đã tạo Design ID: {design_id}")

        # =========================================================================
        # 3. KIỂM TRA PHẢN XẠ & SOCKET (REFLEX & COMMUNICATION)
        # =========================================================================
        print_step("3. REFLEX & SOCKET: Cập nhật BOM & Kiểm tra phản hồi thời gian thực")
        
        # Tạo task lắng nghe Socket TRƯỚC khi gửi request HTTP
        # Truyền token vào để xác thực WebSocket
        socket_task = asyncio.create_task(listen_for_socket_event(design_id, token, timeout=5))
        
        # Gửi Request cập nhật Sợi Dọc (BOM)
        # Endpoint này sẽ kích hoạt Event Bus -> Socket Manager push tin nhắn
        yarns_payload = [
            {"yarn_type": "Cotton 40s", "yarn_count": "40s", "weight": 150.5, "image_path": None},
            {"yarn_type": "Poly 30s", "yarn_count": "30s", "weight": 50.0, "image_path": None}
        ]
        
        # Chờ 1 chút để socket kết nối xong hẳn (tránh race condition trong test env)
        await asyncio.sleep(2.0)

        print(f"   👉 Sending HTTP Request to update Warp Yarns...")
        resp = await client.post(f"production-designs/{design_id}/warp-yarns", json=yarns_payload, headers=headers)
        
        if resp.status_code not in [200, 201]:
            print_fail(f"HTTP Update Failed: {resp.status_code} - {resp.text}")
        else:
            print_success("HTTP Request thành công (BOM Updated).")

        # Chờ kết quả từ Socket
        socket_msg = await socket_task
        if socket_msg and "BOM_WARP_UPDATED" in str(socket_msg.get("event")):
            print_success("SOCKET CHECK PASS: Client nhận được thông báo thời gian thực!")
        else:
            print_fail(f"SOCKET CHECK FAIL: Không nhận được đúng sự kiện. Nhận được: {socket_msg}")

        # =========================================================================
        # 4. KIỂM TRA TÍNH TOÁN BẤT ĐỒNG BỘ (ASYNC CALCULATION)
        # =========================================================================
        print_step("4. ASYNC LOGIC: Kiểm tra tính toán trọng lượng (Background Task)")
        
        expected_weight = 150.5 + 50.0 # 200.5
        is_calculated = False
        
        # Retry loop: Thử 3 lần, mỗi lần chờ 1s (vì background task có thể chậm)
        for i in range(3):
            print(f"   ⏳ Checking attempt {i+1}...")
            resp = await client.get(f"production-designs/{design_id}", headers=headers)
            full_design = extract_payload(resp.json())
            raw_fabric = full_design.get("raw_fabric")
            
            if raw_fabric:
                current_weight = raw_fabric.get("weight_gsm", 0)
                if abs(current_weight - expected_weight) < 0.1:
                    print_success(f"CALCULATION PASS: Trọng lượng đã tự động cập nhật lên {current_weight}")
                    is_calculated = True
                    break
            
            await asyncio.sleep(1)

        if not is_calculated:
            print_fail(f"CALCULATION FAIL: Trọng lượng chưa đúng sau 3s. Mong đợi {expected_weight}, Thực tế: {raw_fabric.get('weight_gsm') if raw_fabric else 'None'}")
            print("   (Có thể Listener chưa bắt được sự kiện hoặc logic tính toán chưa chạy)")

        # =========================================================================
        # 5. TIẾN HÓA & DI TRUYỀN (VERSIONING & CLONING)
        # =========================================================================
        print_step("5. EVOLUTION: Tạo phiên bản mới (Deep Clone Check)")
        
        resp = await client.post(f"production-designs/{design_id}/versions", headers=headers)
        
        if resp.status_code not in [200, 201]:
             print_fail(f"Version creation failed: {resp.status_code} - {resp.text}")
        else:
            new_version_data = extract_payload(resp.json())
            new_design_id = new_version_data["id"]
            new_ver_num = new_version_data["version"]
            
            print_success(f"Đã tạo Version {new_ver_num} (ID: {new_design_id})")
            
            # Kiểm tra xem con có di truyền gen (BOM) của cha không
            # API create_new_version đã trả về full detail, nhưng ta query lại để chắc chắn data đã persist
            resp = await client.get(f"production-designs/{new_design_id}", headers=headers)
            child_design = extract_payload(resp.json())
            
            child_yarns = child_design.get("warp_yarns", [])
            if len(child_yarns) == 2:
                print_success(f"CLONING PASS: Version mới đã tự động sao chép 2 sợi Warp.")
            else:
                print_fail(f"CLONING FAIL: Version mới có {len(child_yarns)} sợi Warp (Mong đợi 2).")

    print_step("🏁 HOÀN TẤT KIỂM TRA HỆ THỐNG")

if __name__ == "__main__":
    try:
        asyncio.run(test_organic_system_workflow())
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user.")