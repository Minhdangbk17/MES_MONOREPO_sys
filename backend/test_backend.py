import pytest
import httpx
import asyncio
import uuid

# Cấu hình URL cơ bản - Đảm bảo KHÔNG có dấu / ở cuối
BASE_URL = "http://localhost:8000/api/v1"

# Thông tin tài khoản test
LOGIN_DATA = {
    "username": "admin",
    "password": "admin123"
}

@pytest.mark.asyncio
async def test_full_workflow():
    # Sử dụng base_url mà không có dấu / ở cuối các request call để tránh ghi đè path
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        
        # --- 1. KIỂM TRA ĐĂNG NHẬP ---
        print("\n🔍 Đang kiểm tra: Đăng nhập...")
        # Lưu ý: Không có dấu "/" ở đầu "auth/login" để nó nối tiếp vào BASE_URL
        # Nếu backend dùng OAuth2PasswordRequestForm, phải dùng 'data=' (form-data)
        login_response = await client.post("auth/login", data=LOGIN_DATA)
        
        if login_response.status_code == 404:
            pytest.fail(f"Thất bại: Endpoint không tồn tại (404). Kiểm tra lại router prefix tại backend. URL thử nghiệm: {login_response.url}")
        
        assert login_response.status_code == 200, f"Đăng nhập thất bại! Code: {login_response.status_code}, Msg: {login_response.text}"
        
        tokens = login_response.json()
        access_token = tokens["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}
        print("✅ Đăng nhập thành công, đã nhận Access Token.")

        # --- 2. KIỂM TRA LẤY THÔNG TIN CÁ NHÂN ---
        print("🔍 Đang kiểm tra: Lấy thông tin cá nhân...")
        me_response = await client.get("auth/me", headers=headers)
        assert me_response.status_code == 200
        me_data = me_response.json()
        assert me_data["username"] == LOGIN_DATA["username"]
        print(f"✅ Xác nhận danh tính: {me_data.get('full_name', 'N/A')}")
        
        # --- DEBUG UI: Phân tích cấu trúc User (Quan trọng cho Frontend) ---
        print(f"   ℹ️  User Data Keys: {list(me_data.keys())}")
        
        # 1. Check Roles
        if "roles" in me_data:
            print(f"   ✅ 'auth/me' có trường 'roles' ({len(me_data['roles'])} roles).")
        else:
            print("   ❌ 'auth/me' THIẾU trường 'roles'. Frontend có thể không biết User là ai.")

        # 2. Check Flattened Permissions (Nguyên nhân phổ biến gây ẩn Form)
        if "permissions" in me_data:
            print(f"   ✅ 'auth/me' có trường 'permissions' phẳng ({len(me_data['permissions'])} quyền).")
            print(f"      👉 Sample: {me_data['permissions'][:3]}...")
        else:
            pytest.fail("❌ LỖI: 'auth/me' vẫn thiếu trường 'permissions'. Frontend sẽ tiếp tục ẩn Form!")

        # --- 3. KIỂM TRA DANH SÁCH USER ---
        print("🔍 Đang kiểm tra: Danh sách người dùng (Roles & Schema)...")
        users_response = await client.get("users/", headers=headers)
        assert users_response.status_code == 200
        users = users_response.json()
        assert isinstance(users, list)
        
        if len(users) > 0:
            # Kiểm tra 'roles' (đảm bảo backend đã .from_orm hoặc dùng tính năng load quan hệ)
            assert "roles" in users[0], "Lỗi: Không tìm thấy trường 'roles' trong User schema!"
            print(f"✅ Đã tải {len(users)} người dùng kèm theo Roles.")

        # --- 3.0 KIỂM TRA TÌM KIẾM USER ---
        print("🔍 Đang kiểm tra: Tìm kiếm User (Search Filter)...")
        # Tìm chính user admin đang đăng nhập
        search_resp = await client.get(f"users/?search={LOGIN_DATA['username']}", headers=headers)
        assert search_resp.status_code == 200
        search_results = search_resp.json()
        if len(search_results) > 0 and search_results[0]['username'] == LOGIN_DATA['username']:
            print(f"✅ Tìm kiếm hoạt động tốt. Tìm thấy: {search_results[0]['username']}")
        else:
            print(f"⚠️ Tìm kiếm không trả về kết quả mong đợi.")

        # --- 3.1 KIỂM TRA DỮ LIỆU FORM (DEBUG UI) ---
        print("🔍 Đang kiểm tra: API hỗ trợ Form 'Thêm mới User'...")
        # Kiểm tra API Roles (Frontend cần cái này để render dropdown chọn quyền)
        roles_response = await client.get("roles/", headers=headers)
        if roles_response.status_code == 404:
             print("❌ LỖI: Endpoint 'GET /roles/' không tồn tại. Frontend không thể tải danh sách quyền!")
        elif roles_response.status_code == 200:
             roles_data = roles_response.json()
             print(f"✅ API Roles hoạt động. Tìm thấy {len(roles_data)} roles.")
             if len(roles_data) > 0:
                 first_role = roles_data[0]
                 print(f"   ℹ️  Role Keys: {list(first_role.keys())}")
                 if "label" in first_role:
                     print("   ✅ Role đã có trường 'label'. Dropdown trên Frontend sẽ hiển thị đúng.")
                 else:
                     print("   ❌ Vẫn thiếu trường 'label'!")
        else:
             print(f"⚠️ API Roles trả về code: {roles_response.status_code}")
        
        # Kiểm tra Legacy API (Frontend cũ)
        print("🔍 Đang kiểm tra: Legacy API (Backward Compatibility)...")
        legacy_roles = await client.get("users/roles", headers=headers)
        if legacy_roles.status_code == 200:
            print("✅ Legacy API 'GET /users/roles' hoạt động (Frontend cũ sẽ chạy OK).")
            
            # Kiểm tra thêm PATCH legacy (Save Permissions)
            roles_list = legacy_roles.json()
            if roles_list:
                # --- DEBUG DATA STRUCTURE ---
                print(f"   ℹ️  Dữ liệu Role mẫu: {roles_list[0]}")
                print(f"   👉 Frontend cần map các trường này vào Dropdown: {list(roles_list[0].keys())}")
                
                role_id = roles_list[0]['id']
                # Gửi request rỗng để check route tồn tại (kỳ vọng 422 thay vì 404)
                legacy_patch = await client.patch(f"users/roles/{role_id}/permissions", json={}, headers=headers)
                if legacy_patch.status_code == 422:
                     print(f"✅ Legacy API 'PATCH /users/roles/{{id}}/permissions' hoạt động (Route tồn tại).")
                elif legacy_patch.status_code == 404:
                     print(f"❌ LỖI: Legacy API 'PATCH /users/roles/{{id}}/permissions' không tồn tại (404).")
        else:
            print(f"⚠️ Legacy API 'GET /users/roles' thất bại: {legacy_roles.status_code}")

        # --- 3.2 THỰC HIỆN TẠO USER (Write Action) ---
        print("🔍 Đang kiểm tra: Tạo User mới để sinh Audit Log...")
        # Lấy role_id từ kết quả bước trước (nếu có)
        role_id = roles_data[0]['id'] if 'roles_data' in locals() and roles_data else None
        
        new_user_payload = {
            "username": f"test_auto_{uuid.uuid4().hex[:6]}",
            "email": f"test_{uuid.uuid4().hex[:6]}@example.com",
            "full_name": "Automated Test User",
            "password": "StrongPassword123!",
            "is_active": True,
            "role_ids": [role_id] if role_id else []
        }

        # --- DEBUG CHO FRONTEND ---
        print(f"   ℹ️  [DEBUG FRONTEND] Payload mẫu JSON hợp lệ:")
        print(f"   POST {BASE_URL}/users/")
        print(f"   Body: {new_user_payload}")
        print(f"   👉 Hãy so sánh với request trong Network Tab của trình duyệt.")
        print(f"   👉 Chú ý: 'role_ids' phải là mảng UUID (VD: ['uuid...']), KHÔNG phải mảng object.")

        create_response = await client.post("users/", json=new_user_payload, headers=headers)
        if create_response.status_code == 200:
             print(f"✅ API Create User hoạt động tốt. Đã tạo: {new_user_payload['username']}")
        elif create_response.status_code == 422:
             print(f"❌ API trả về 422 (Validation Error). Frontend gửi sai cấu trúc dữ liệu!")
             print(f"   Chi tiết lỗi từ Backend: {create_response.json()}")
        else:
             print(f"❌ API Create User thất bại: {create_response.status_code} - {create_response.text}")

        # --- 3.2b KIỂM TRA TẠO TRÙNG USER (Error Handling) ---
        # Đảm bảo Backend trả về lỗi dễ hiểu khi user đã tồn tại
        duplicate_response = await client.post("users/", json=new_user_payload, headers=headers)
        if duplicate_response.status_code == 400:
            print(f"✅ Backend chặn trùng lặp tốt (Trả về 400). Msg: {duplicate_response.json().get('detail')}")

        # --- 3.3 KIỂM TRA KHÓA TÀI KHOẢN (Toggle Status) ---
        print("🔍 Đang kiểm tra: Tính năng Khóa tài khoản (Toggle Status)...")
        if create_response.status_code == 200:
            created_user_id = create_response.json()["id"]
            toggle_resp = await client.patch(f"users/{created_user_id}/toggle-status", headers=headers)
            if toggle_resp.status_code == 200:
                status_text = "Active" if toggle_resp.json()["is_active"] else "Inactive"
                print(f"✅ Đã đổi trạng thái user thành: {status_text}")
            else:
                print(f"❌ Lỗi Toggle Status: {toggle_resp.status_code}")

        # --- 4. KIỂM TRA AUDIT LOG ---
        print("🔍 Đang kiểm tra: Lịch sử thao tác (Audit Log)...")
        user_info = me_response.json()
        user_id = user_info.get("id")
        if user_id:
            audit_response = await client.get(f"users/{user_id}/audit", headers=headers)
            assert audit_response.status_code == 200
            logs = audit_response.json()
            print(f"✅ Audit Log hoạt động, đã nhận {len(logs)} bản ghi.")
            
            # --- DEBUG: In chi tiết log để xem User đã làm gì ---
            if len(logs) > 0:
                print("   📝 Chi tiết 3 hành động gần nhất:")
                for log in logs[:3]:
                    # Thử lấy target_table hoặc table_name (phòng trường hợp alias)
                    table = log.get('target_table') or log.get('table_name')
                    if table:
                        print(f"      - [{log.get('action')}] trên bảng [{table}] lúc {log.get('created_at')}")
                    else:
                        print(f"      ❌ Vẫn lỗi [None] table! Dữ liệu nhận được: {log}")
        else:
            print("⚠️ Bỏ qua Audit Log do không tìm thấy user_id.")

        # --- 5. KIỂM TRA PHÂN QUYỀN ---
        print("🔍 Đang kiểm tra: Bảo mật (401 Unauthorized)...")
        # Tạo client mới không có header Authorization
        async with httpx.AsyncClient(base_url=BASE_URL) as guest_client:
            no_auth_response = await guest_client.get("users/")
            assert no_auth_response.status_code == 401
            print("✅ Bảo mật hoạt động tốt: Chặn truy cập không token.")

if __name__ == "__main__":
    try:
        asyncio.run(test_full_workflow())
    except httpx.ConnectError:
        print("\n" + "="*60)
        print(f"❌ LỖI KẾT NỐI: Không tìm thấy Server tại {BASE_URL}")
        print("👉 HƯỚNG DẪN: Hãy mở một terminal khác và chạy: python backend/main.py")
        print("="*60)