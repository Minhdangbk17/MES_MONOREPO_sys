import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import { Toaster } from 'sonner'; // Thư viện thông báo

// 1. Import Layouts
import { AuthProvider } from './context/AuthProvider';
import AuthLayout from './layouts/AuthLayout';
import AdminLayout from './layouts/AdminLayout';

// 2. Import Features Pages
// (Đảm bảo đường dẫn import đúng với cấu trúc thư mục bạn đã tạo)
import Login from './features/auth/pages/Login';
import UserManagementPage from './features/users/pages/UserManagementPage';
import PermissionMatrix from './features/rbac/components/PermissionMatrix'; // Hoặc bọc trong Page wrapper
import AuditLogViewer from './features/audit/pages/AuditLogViewer';

// 3. Cấu hình QueryClient (Global Cache Settings)
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Dữ liệu được coi là "tươi" trong 1 phút. Sau 1 phút nếu user quay lại tab, nó sẽ fetch lại.
      staleTime: 1000 * 60 * 1, 
      
      // Không tự động fetch lại khi cửa sổ trình duyệt focus (để tránh spam API trong môi trường Dev)
      refetchOnWindowFocus: false,
      
      // Thử lại 1 lần nếu API lỗi (mạng chập chờn) trước khi báo lỗi hẳn
      retry: 1, 
    },
  },
});

// 4. Placeholder cho trang Dashboard (Nếu chưa làm)
const DashboardPlaceholder = () => (
  <div className="p-4">
    <h2 className="text-2xl font-bold mb-4">Bảng điều khiển sản xuất (OEE)</h2>
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div className="h-32 bg-blue-50 border border-blue-100 rounded-lg p-4 flex flex-col justify-center">
        <span className="text-blue-600 font-medium">Hiệu suất máy móc</span>
        <span className="text-3xl font-bold text-slate-800">87.5%</span>
      </div>
      <div className="h-32 bg-green-50 border border-green-100 rounded-lg p-4 flex flex-col justify-center">
        <span className="text-green-600 font-medium">Sản lượng hôm nay</span>
        <span className="text-3xl font-bold text-slate-800">12,450 SP</span>
      </div>
      <div className="h-32 bg-orange-50 border border-orange-100 rounded-lg p-4 flex flex-col justify-center">
        <span className="text-orange-600 font-medium">Cảnh báo lỗi</span>
        <span className="text-3xl font-bold text-slate-800">3</span>
      </div>
    </div>
  </div>
);

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* --- NHÓM PUBLIC ROUTES (Login) --- */}
            <Route element={<AuthLayout />}>
              <Route path="/login" element={<Login />} />
            </Route>

            {/* --- NHÓM PRIVATE ROUTES (Admin/MES System) --- */}
            <Route element={<AdminLayout />}>
              {/* Trang chủ: Dashboard */}
              <Route path="/" element={<DashboardPlaceholder />} />

              {/* Module: Quản lý nhân sự */}
              <Route path="/users" element={<UserManagementPage />} />

              {/* Module: Phân quyền RBAC */}
              {/* Lưu ý: Component PermissionMatrix nên được bọc trong một container có padding đẹp */}
              <Route 
                path="/rbac" 
                element={
                  <div className="space-y-6">
                    {/* Có thể thêm PageHeader ở đây nếu chưa có trong component */}
                    <PermissionMatrix />
                  </div>
                } 
              />

              {/* Module: Nhật ký truy vết */}
              <Route path="/audit-logs" element={<AuditLogViewer />} />

              {/* Xử lý 404 bên trong Admin Layout (vẫn hiện Sidebar) */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>

        {/* Toaster: Nơi hiển thị thông báo popup (Success/Error)
          richColors: Tự động tô màu xanh/đỏ theo loại thông báo
          position: Góc trên bên phải chuẩn UX
        */}
        <Toaster richColors position="top-right" closeButton />
        
        {/* Devtools: Chỉ hiện khi chạy ở localhost để debug query */}
        <ReactQueryDevtools initialIsOpen={false} />
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;