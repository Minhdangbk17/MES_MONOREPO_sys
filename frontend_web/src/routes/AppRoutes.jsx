import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import AdminLayout from '../layouts/AdminLayout';
import Dashboard from '../modules/dashboard/Dashboard';
import UserManagementPage from '../modules/users/pages/UserManagementPage';
import RolePermissionMatrix from '../modules/users/components/RolePermissionMatrix';
import AuditLogViewer from '../modules/users/components/AuditLogViewer';
import Login from '../modules/auth/pages/Login';
import withAuthorization from '../core/hoc/withAuthorization';

// Bảo vệ trang bằng quyền tối cao từ dữ liệu seed
const AdminUserPage = withAuthorization(UserManagementPage, 'sys:admin_access');
const AdminRolePage = withAuthorization(RolePermissionMatrix, 'sys:admin_access');
const AdminAuditPage = withAuthorization(AuditLogViewer, 'sys:admin_access');

const AppRoutes = () => {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      
      {/* QUAN TRỌNG: AdminLayout bọc các Route con. 
          Các path con như "users" sẽ được render vào vị trí <Outlet /> trong AdminLayout.
      */}
      <Route path="/" element={<AdminLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="users" element={<AdminUserPage />} />
        <Route path="roles" element={<AdminRolePage />} />
        <Route path="audit-logs" element={<AdminAuditPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export default AppRoutes;