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
import Login from './features/auth/pages/Login';
import UserManagementPage from './features/users/pages/UserManagementPage';
import PermissionMatrix from './features/rbac/components/PermissionMatrix';
import AuditLogViewer from './features/audit/pages/AuditLogViewer';

// --- IMPORT MODULE MỚI: THIẾT KẾ SẢN XUẤT ---
import { DesignListPage } from './features/production_design/pages/DesignListPage';
import { DesignDetailPage } from './features/production_design/pages/DesignDetailPage';

// 3. Cấu hình QueryClient (Global Cache Settings)
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 1, // 1 phút
      refetchOnWindowFocus: false,
      retry: 1, 
    },
  },
});

// 4. Placeholder cho trang Dashboard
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

              {/* Module: Thiết kế sản xuất (NEW) */}
              <Route path="/production-designs" element={<DesignListPage />} />
              <Route path="/production-designs/:id" element={<DesignDetailPage />} />

              {/* Module: Phân quyền RBAC */}
              <Route 
                path="/rbac" 
                element={
                  <div className="space-y-6">
                    <PermissionMatrix />
                  </div>
                } 
              />

              {/* Module: Nhật ký truy vết */}
              <Route path="/audit-logs" element={<AuditLogViewer />} />

              {/* Xử lý 404 bên trong Admin Layout */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>

        <Toaster richColors position="top-right" closeButton />
        <ReactQueryDevtools initialIsOpen={false} />
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;