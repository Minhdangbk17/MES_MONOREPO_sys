import React, { useEffect } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/stores/useAuthStore';
import Sidebar from './Sidebar';
import { LoadingScreen } from '@/components/common/LoadingScreen';
import { cn } from '@/lib/utils';

const AdminLayout = () => {
  const { isAuthenticated, user, isLoading, fetchMe } = useAuthStore();
  const location = useLocation();
  
  // Trạng thái collapsed lấy từ store (đồng bộ với Sidebar)
  const isCollapsed = user?.preferences?.sidebar_collapsed ?? false;

  // 1. Double Check: Nếu có token mà chưa có user data, thử fetch lại
  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token && !isAuthenticated && !isLoading) {
      fetchMe();
    }
  }, [isAuthenticated, isLoading, fetchMe]);

  // 2. Loading State
  if (isLoading) {
    return <LoadingScreen fullScreen text="Đang tải dữ liệu hệ thống..." />;
  }

  // 3. Guard: Chưa đăng nhập -> Login
  if (!isAuthenticated) {
    // Lưu lại trang đang đứng để sau khi login thì redirect lại đúng chỗ đó
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Sidebar cố định bên trái */}
      <Sidebar />

      {/* Main Content Area */}
      <main 
        className={cn(
          "flex-1 transition-all duration-300 ease-in-out min-h-screen flex flex-col",
          // Margin left thay đổi tùy theo trạng thái Sidebar
          isCollapsed ? "ml-[70px]" : "ml-[240px]"
        )}
      >
        {/* Nội dung thay đổi (Outlet) */}
        <div className="p-6 md:p-8 flex-1 overflow-x-hidden">
          <Outlet />
        </div>
        
        {/* Footer (Optional) */}
        <footer className="py-4 px-8 text-center text-xs text-slate-400 border-t">
          MES System v2.0 &bull; {new Date().getFullYear()} &bull; Powered by React & FastAPI
        </footer>
      </main>
    </div>
  );
};

export default AdminLayout;