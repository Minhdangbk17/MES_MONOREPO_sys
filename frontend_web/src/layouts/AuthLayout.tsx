import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/stores/useAuthStore';
import { LoadingScreen } from '@/components/common/LoadingScreen';

const AuthLayout = () => {
  const { isAuthenticated, isLoading } = useAuthStore();
  const location = useLocation();

  // Nếu đang loading (F5 lại trang), hiện màn hình chờ
  if (isLoading) return <LoadingScreen fullScreen text="Đang xác thực phiên làm việc..." />;

  // Nếu đã đăng nhập, đá về trang chủ (Dashboard)
  // state?.from lưu lại trang user muốn vào trước đó (nếu có)
  if (isAuthenticated) {
    const from = (location.state as any)?.from?.pathname || '/';
    return <Navigate to={from} replace />;
  }

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-slate-50">
      {/* Background decoration (Optional) */}
      <div className="absolute inset-0 z-0 overflow-hidden">
        <div className="absolute -top-[50%] -left-[50%] h-[200%] w-[200%] bg-white/50 rotate-12 transform-gpu blur-3xl" />
      </div>

      {/* Content Container */}
      <div className="relative z-10 w-full max-w-md px-4">
        <div className="mb-8 text-center">
          <h1 className="text-3xl font-bold tracking-tight text-blue-700">MES SYSTEM</h1>
          <p className="text-sm text-slate-500 mt-2">Hệ thống điều hành sản xuất thông minh</p>
        </div>
        
        {/* Nơi render trang Login */}
        <Outlet />
        
        <div className="mt-8 text-center text-xs text-slate-400">
          &copy; 2026 Smart Factory Project. All rights reserved.
        </div>
      </div>
    </div>
  );
};

export default AuthLayout;