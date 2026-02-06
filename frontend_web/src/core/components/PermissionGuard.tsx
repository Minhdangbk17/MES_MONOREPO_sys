import React from 'react';
import { useAuthStore } from '../../stores/useAuthStore';

interface PermissionGuardProps {
  /**
   * Mã quyền cần kiểm tra (Ví dụ: 'users:create', 'production:approve')
   */
  permission: string;
  
  /**
   * Component con cần được bảo vệ
   */
  children: React.ReactNode;
  
  /**
   * Hành động khi không có quyền:
   * - 'hide': Ẩn hoàn toàn (Mặc định)
   * - 'disable': Hiển thị nhưng làm mờ và không cho tương tác
   */
  fallbackType?: 'hide' | 'disable';
}

export const PermissionGuard: React.FC<PermissionGuardProps> = ({ 
  permission, 
  children, 
  fallbackType = 'hide' 
}) => {
  // Kết nối với Zustand Store để lấy hàm kiểm tra quyền
  // Selector giúp component chỉ re-render khi logic quyền thay đổi
  const hasPermission = useAuthStore((state) => state.hasPermission);
  
  const isAllowed = hasPermission(permission);

  // TRƯỜNG HỢP 1: Có quyền -> Render bình thường
  if (isAllowed) {
    return <>{children}</>;
  }

  // TRƯỜNG HỢP 2: Không có quyền & Action là 'hide' -> Return null (Không render gì cả)
  if (fallbackType === 'hide') {
    return null;
  }

  // TRƯỜNG HỢP 3: Không có quyền & Action là 'disable'
  // Logic: Clone element con và ép thêm prop `disabled` + style mờ đi
  if (fallbackType === 'disable') {
    return (
      <>
        {React.Children.map(children, (child) => {
          // Chỉ can thiệp nếu child là một React Element hợp lệ
          if (React.isValidElement(child)) {
            return React.cloneElement(child as React.ReactElement<any>, {
              disabled: true,
              'aria-disabled': true, // Hỗ trợ Accessibility
              title: 'Bạn không có quyền thực hiện thao tác này', // Tooltip mặc định
              style: {
                ...(child.props.style || {}),
                opacity: 0.5,
                pointerEvents: 'none', // Chặn mọi click chuột
                cursor: 'not-allowed',
              },
            });
          }
          return child;
        })}
      </>
    );
  }

  return null;
};