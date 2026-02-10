import React, { useMemo } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Users, 
  ShieldCheck, 
  History, 
  Settings,
  LogOut,
  ChevronLeft,
  ChevronRight,
  Factory,
  PenTool // <--- Icon cho module Thiết kế
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { useAuthStore } from '@/stores/useAuthStore';
import { Button } from '@/components/ui/button';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';

// Định nghĩa cấu trúc Menu
interface MenuItem {
  title: string;
  path: string;
  icon: React.ElementType;
  permission?: string; // Nếu null thì ai cũng thấy
}

const MENU_ITEMS: MenuItem[] = [
  { 
    title: 'Bảng điều khiển', 
    path: '/', 
    icon: LayoutDashboard 
  },
  { 
    title: 'Quản lý nhân sự', 
    path: '/users', 
    icon: Users, 
    permission: 'users:view' 
  },
  { 
    title: 'Thiết kế sản xuất',  // <--- Module mới
    path: '/production-designs', 
    icon: PenTool, 
    permission: 'design:view' 
  },
  { 
    title: 'Kế hoạch sản xuất',
    path: '/production',
    icon: Factory,
    permission: 'production:view'
  },
  { 
    title: 'Phân quyền (RBAC)', 
    path: '/rbac', 
    icon: ShieldCheck, 
    permission: 'sys:admin_access' // Chỉ admin
  },
  { 
    title: 'Nhật ký truy vết', 
    path: '/audit-logs', 
    icon: History, 
    permission: 'sys:admin_access' 
  }
];

const Sidebar = () => {
  const location = useLocation();
  const { user, logout, hasPermission, updatePreferences } = useAuthStore();
  
  // Lấy trạng thái collapsed từ preferences (hoặc mặc định false)
  const isCollapsed = user?.preferences?.sidebar_collapsed ?? false;

  // Lọc menu dựa trên quyền
  const filteredMenu = useMemo(() => {
    return MENU_ITEMS.filter(item => {
      if (!item.permission) return true;
      return hasPermission(item.permission);
    });
  }, [hasPermission]);

  const toggleSidebar = () => {
    updatePreferences({ sidebar_collapsed: !isCollapsed });
  };

  return (
    <aside 
      className={cn(
        "flex flex-col border-r bg-slate-900 text-slate-300 transition-all duration-300 ease-in-out h-screen fixed left-0 top-0 z-40",
        isCollapsed ? "w-[70px]" : "w-[240px]"
      )}
    >
      {/* 1. Header Logo */}
      <div className="h-16 flex items-center justify-center border-b border-slate-800 shrink-0">
        {isCollapsed ? (
          <span className="font-bold text-xl text-blue-500">M</span>
        ) : (
          <span className="font-bold text-xl tracking-wider text-white">
            MES <span className="text-blue-500">PRO</span>
          </span>
        )}
      </div>

      {/* 2. Menu Items (Scrollable) */}
      <div className="flex-1 overflow-y-auto py-4 space-y-1 px-3">
        {filteredMenu.map((item) => (
          <TooltipProvider key={item.path} delayDuration={0}>
            <Tooltip>
              <TooltipTrigger asChild>
                <NavLink
                  to={item.path}
                  className={({ isActive }) => cn(
                    "flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors",
                    isActive 
                      ? "bg-blue-600 text-white shadow-md shadow-blue-900/20" 
                      : "hover:bg-slate-800 hover:text-white",
                    isCollapsed && "justify-center px-0"
                  )}
                >
                  <item.icon className={cn("h-5 w-5 shrink-0", isCollapsed ? "mr-0" : "")} />
                  
                  {!isCollapsed && (
                    <span className="truncate">{item.title}</span>
                  )}
                </NavLink>
              </TooltipTrigger>
              {/* Chỉ hiện Tooltip khi collapsed */}
              {isCollapsed && (
                <TooltipContent side="right" className="bg-slate-800 text-white border-slate-700">
                  {item.title}
                </TooltipContent>
              )}
            </Tooltip>
          </TooltipProvider>
        ))}
      </div>

      {/* 3. Footer Actions */}
      <div className="p-3 border-t border-slate-800 bg-slate-950 shrink-0">
        {/* Toggle Button */}
        <Button 
          variant="ghost" 
          size="sm" 
          className="w-full mb-2 text-slate-400 hover:text-white hover:bg-slate-800"
          onClick={toggleSidebar}
        >
          {isCollapsed ? <ChevronRight className="h-4 w-4" /> : (
            <div className="flex items-center justify-between w-full">
              <span className="text-xs">Thu gọn menu</span>
              <ChevronLeft className="h-4 w-4" />
            </div>
          )}
        </Button>

        {/* User Info & Logout */}
        <div className={cn("flex items-center gap-3 pt-2", isCollapsed ? "justify-center flex-col" : "")}>
          <div className="h-8 w-8 rounded-full bg-blue-600 flex items-center justify-center text-white font-bold text-xs shrink-0">
            {user?.full_name?.charAt(0) || 'U'}
          </div>
          
          {!isCollapsed && (
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">{user?.full_name}</p>
              <p className="text-xs text-slate-500 truncate">{user?.username}</p>
            </div>
          )}
          
          <Button 
            variant="ghost" 
            size="icon" 
            className="text-red-400 hover:text-red-300 hover:bg-red-400/10 h-8 w-8 shrink-0"
            onClick={logout}
            title="Đăng xuất"
          >
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;