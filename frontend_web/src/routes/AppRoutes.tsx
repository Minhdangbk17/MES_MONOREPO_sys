import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

// Layouts
import AdminLayout from '../layouts/AdminLayout';
import AuthLayout from '../layouts/AuthLayout';

// Auth
import Login from '../features/auth/Login';
import { useAuth } from '../core/hooks/useAuth';

// Features - Dashboard
import Dashboard from '../features/dashboard/Dashboard'; // Giả định bạn đã có hoặc dùng Placeholder

// Features - Users & RBAC
import UserManagementPage from '../features/users/pages/UserManagementPage';
import PermissionMatrix from '../features/rbac/components/PermissionMatrix';

// Features - Audit
import AuditLogViewer from '../features/audit/pages/AuditLogViewer';

// Features - Production Design (Module mới)
import { DesignListPage } from '../features/production_design/pages/DesignListPage';
import { DesignDetailPage } from '../features/production_design/pages/DesignDetailPage';

// HOC bảo vệ quyền (Optional: Nếu bạn muốn dùng HOC, hoặc dùng logic check trong Page)
// Tạm thời ta dùng cơ chế check quyền đơn giản bên trong Sidebar/Layout hoặc Page level.

const AppRoutes = () => {
  return (
    <Routes>
      {/* --- PUBLIC ROUTES --- */}
      <Route element={<AuthLayout />}>
        <Route path="/login" element={<Login />} />
      </Route>
      
      {/* --- PROTECTED ROUTES (ADMIN) --- */}
      <Route path="/" element={<AdminLayout />}>
        {/* Dashboard */}
        <Route index element={<Dashboard />} />
        
        {/* Module: Quản lý nhân sự */}
        <Route path="users" element={<UserManagementPage />} />
        
        {/* Module: Phân quyền (RBAC) */}
        <Route path="rbac" element={<PermissionMatrix />} /> 
        
        {/* Module: Nhật ký hệ thống */}
        <Route path="audit-logs" element={<AuditLogViewer />} />

        {/* Module: Thiết kế sản xuất */}
        <Route path="production-designs">
          <Route index element={<DesignListPage />} />
          <Route path="create" element={<DesignDetailPage />} /> {/* Tái sử dụng form Detail để tạo mới */}
          <Route path=":id" element={<DesignDetailPage />} />
        </Route>
      </Route>

      {/* --- CATCH ALL --- */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export default AppRoutes;