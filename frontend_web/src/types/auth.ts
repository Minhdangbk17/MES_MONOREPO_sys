// src/types/auth.ts

// 1. Permission (Quyền hạn)
export interface Permission {
  id: string;
  name: string;        // Key: 'users:view', 'production:approve'
  module: string;
  description?: string;
}

// 2. Role (Vai trò)
export interface Role {
  id: string;
  name: string;
  description?: string;
  permissions: Permission[];
}

// 3. User Preferences (Cấu hình cá nhân)
export interface UserPreferences {
  theme?: 'light' | 'dark' | 'system';
  language?: 'vi' | 'en';
  sidebar_collapsed?: boolean;
}

// 4. User (Người dùng hệ thống)
export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
  
  roles: Role[];
  preferences?: UserPreferences; // Đánh dấu optional để tránh lỗi nếu backend chưa trả về
  
  last_login?: string;
  locked_until?: string | null;
  created_at?: string;
}

// 5. Login Response
export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}