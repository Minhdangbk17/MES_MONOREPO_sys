import { useEffect, useCallback, useMemo } from 'react';
import { useAuthStore } from '../../modules/auth/authSlice';

/**
 * Custom Hook: useAuth
 * Cung cấp giao diện tiện lợi để truy cập trạng thái người dùng và các hàm hành động.
 * Tích hợp logic "làm phẳng" (Flatten) quyền hạn từ cấu trúc Roles -> Permissions.
 */
export const useAuth = () => {
  const { 
    user, 
    isAuthenticated, 
    login, 
    logout, 
    fetchMe, 
    loading,
    preferences,
    updatePreferences,
  } = useAuthStore();

  /**
   * Tự động nạp lại thông tin người dùng khi F5 trình duyệt.
   * Nếu có Token nhưng Store trống, hệ thống sẽ tự nạp lại dữ liệu cá nhân.
   */
  useEffect(() => {
    const initAuth = async () => {
      const token = localStorage.getItem('access_token');
      if (token && !user && !loading) {
        await fetchMe();
      }
    };

    initAuth();
  }, [user, loading, fetchMe]);

  /**
   * permissions: Làm phẳng danh sách permissions từ cấu trúc lồng nhau của Backend.
   * Logic: Duyệt qua từng Role -> Lấy mảng permissions bên trong -> Chuyển thành mảng string tên quyền.
   * Output ví dụ: ['users:view', 'fabric:edit', 'production:approve']
   */
  const permissions = useMemo(() => {
    if (!user?.roles) return [];
    
    const flattened = user.roles.reduce((acc, role) => {
      const rolePerms = role.permissions?.map(p => p.name) || [];
      return [...acc, ...rolePerms];
    }, []);

    // Loại bỏ các quyền trùng lặp nếu người dùng thuộc nhiều Role có chung Permission
    return [...new Set(flattened)];
  }, [user?.roles]);

  /**
   * hasPermission: Hàm helper kiểm tra quyền hạn của người dùng.
   * @param {string} requiredPerm - Tên quyền cần kiểm tra (Ví dụ: 'users:view')
   * @returns {boolean}
   */
  const hasPermission = useCallback((requiredPerm) => {
    // Nếu là Superuser, luôn cho phép mọi thao tác
    if (user?.is_superuser) return true;
    return permissions.includes(requiredPerm);
  }, [permissions, user?.is_superuser]);

  /**
   * isAdmin: Kiểm tra nhanh xem người dùng có vai trò quản trị viên hay không.
   */
  const isAdmin = useMemo(() => {
    return user?.is_superuser || user?.roles?.some(
      (role) => role.name.toLowerCase() === 'admin'
    ) || false;
  }, [user]);

  /**
   * roleDisplay: Chuỗi hiển thị danh sách các vai trò của người dùng.
   * Ví dụ: "ADMIN, QUẢN LÝ SẢN XUẤT"
   */
  const roleDisplay = useMemo(() => {
    return user?.roles?.map(r => r.name.toUpperCase()).join(', ') || 'NHÂN VIÊN';
  }, [user?.roles]);

  return { 
    // State
    user, 
    isAuthenticated, 
    permissions,
    loading,
    preferences,
    isAdmin,
    roleDisplay,
    
    // Actions
    login, 
    logout, 
    fetchMe, 
    updatePreferences,
    hasPermission 
  };
};