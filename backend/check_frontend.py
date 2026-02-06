# backend/check_frontend.py
import time
from playwright.sync_api import sync_playwright

# CẤU HÌNH (Thay đổi theo port thực tế của bạn)
FRONTEND_URL = "http://localhost:3000"  # Port của React/Vite
BACKEND_API = "http://localhost:8000"   # Port của FastAPI

def run_test():
    print("🤖 Đang khởi động Robot kiểm tra Frontend...")
    
    with sync_playwright() as p:
        # headless=False để bạn nhìn thấy trình duyệt nó tự chạy
        # headless=True để chạy ngầm (nhanh hơn)
        browser = p.chromium.launch(headless=False, slow_mo=500) 
        page = browser.new_page()

        try:
            # 1. TEST LOGIN
            print(f"1️⃣  Đang truy cập: {FRONTEND_URL}/login")
            page.goto(f"{FRONTEND_URL}/login")
            
            # Điền form (Cần inspect ID hoặc name của input trên frontend để điền chính xác)
            # Ở đây tôi giả định bạn dùng input có name="username" hoặc type="text"
            # Nếu không tìm thấy, bạn cần sửa selector bên dưới cho khớp code React
            page.fill("input[type='text']", "admin") 
            page.fill("input[type='password']", "admin123")
            
            print("   -> Bấm nút đăng nhập...")
            page.click("button[type='submit']")

            # 2. CHỜ VÀO DASHBOARD
            # Chờ URL thay đổi hoặc chờ một element đặc trưng của dashboard xuất hiện
            try:
                page.wait_for_url("**/dashboard", timeout=5000) # Giả sử login xong vào dashboard
                print("✅ Login thành công!")
            except:
                print("⚠️  Cảnh báo: Không chuyển hướng vào /dashboard, kiểm tra lại Login.")

            # 3. TEST TRANG AUDIT LOG (Nơi hay bị lỗi trắng trang)
            target_url = f"{FRONTEND_URL}/audit-logs"
            print(f"2️⃣  Đang chuyển hướng đến: {target_url}")
            page.goto(target_url)

            # 4. KIỂM TRA CRASH (WHITE SCREEN)
            print("   -> Đang chờ hiển thị bảng dữ liệu...")
            
            # Logic: Nếu React crash, thẻ <table> sẽ không bao giờ xuất hiện.
            # Ta chờ 5 giây, nếu tìm thấy table -> OK.
            try:
                page.wait_for_selector("table", timeout=5000)
                print("✅ FRONTEND HOẠT ĐỘNG TỐT! (Bảng dữ liệu đã hiện)")
                
                # Bonus: Chụp ảnh màn hình làm bằng chứng
                page.screenshot(path="frontend_success.png")
                print("📸 Đã chụp ảnh màn hình: frontend_success.png")
                
            except Exception:
                print("❌ LỖI NGHIÊM TRỌNG: Không tìm thấy bảng dữ liệu!")
                print("   -> Khả năng cao là màn hình trắng (White Screen of Death).")
                page.screenshot(path="frontend_crash.png")
                
        except Exception as e:
            print(f"❌ Có lỗi xảy ra trong quá trình test: {str(e)}")
            page.screenshot(path="frontend_error.png")
        
        finally:
            browser.close()
            print("🤖 Kết thúc kiểm tra.")

if __name__ == "__main__":
    run_test()