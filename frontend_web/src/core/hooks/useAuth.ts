import { useAuthStore } from "@/stores/useAuthStore";
import { useCallback } from "react";

export const useAuth = () => {
  const { user, login, logout, isAuthenticated } = useAuthStore();

  // FIX LỖI: Thêm dấu ? (Optional chaining) và ?? false
  // Để nếu user là null (chưa đăng nhập), nó sẽ trả về false thay vì báo lỗi crash app
  const hasRole = useCallback((role: string) => {
    return user?.roles?.some((r: any) => 
      (typeof r === 'string' ? r === role : r?.name === role)
    ) ?? false;
  }, [user]);

  const hasPermission = useCallback((permission: string) => {
    // Lỗi "reading 'some'" thường xuất phát từ đây khi user.permissions = undefined
    return user?.permissions?.some((p: string) => p === permission) ?? false;
  }, [user]);

  return { 
    user, 
    login, 
    logout, 
    isAuthenticated, 
    hasRole,
    hasPermission,
    isLoading: false // Hoặc lấy từ store nếu có
  };
};