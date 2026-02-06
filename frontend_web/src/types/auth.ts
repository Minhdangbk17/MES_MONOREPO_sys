/**
 * src/types/auth.ts
 * Định nghĩa Entities cho hệ thống Authentication & Authorization (RBAC).
 */

// 1. Permission (Quyền hạn)
export interface Permission {
  id: string;          // UUIDv7
  name: string;        // Key định danh: 'users:view', 'production:approve'
  module: string;      // Nhóm chức năng: 'users', 'warehouse', 'reports'
  description?: string; // Mô tả dễ hiểu: "Xem danh sách nhân viên"
}

// 2. Role (Vai trò)
export interface Role {
  id: string;          // UUIDv7
  name: string;        // Tên vai trò: 'Admin', 'Operator'
  description?: string;
  permissions: Permission[]; // Danh sách quyền thuộc vai trò này
  created_at?: string; // ISO 8601 Date String
  updated_at?: string;
}

// 3. User Preferences (Cấu hình cá nhân)
export interface UserPreferences {
  theme: 'light' | 'dark' | 'system';
  language: 'vi' | 'en';
  sidebar_collapsed: boolean;
  notifications_enabled?: boolean;
}

// 4. User (Người dùng hệ thống)
export interface User {
  id: string;          // UUIDv7
  username: string;
  email: string;
  full_name: string;
  is_active: boolean;  // Trạng thái kích hoạt
  is_superuser: boolean; // Admin tối cao (Bypass permissions)
  
  // RBAC: Một user có thể có nhiều vai trò
  roles: Role[];
  
  // Flatten Permissions: Mảng chứa tất cả quyền từ các Roles gộp lại
  // Frontend tự tính toán hoặc Backend trả về để tiện check nhanh
  all_permissions?: string[]; 

  preferences: UserPreferences;
  
  // Security fields
  last_login?: string;
  locked_until?: string | null; // Thời điểm mở khóa nếu đang bị tạm khóa
  
  created_at: string;
  updated_at: string;
}

// 5. Login Response (Trả về khi đăng nhập thành công)
export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
  expires_in: number; // Thời gian hết hạn (giây)
  user: User;         // Thông tin user kèm theo (để đỡ phải gọi /me ngay lập tức)
}

// 6. Token Payload (Dữ liệu giải mã từ JWT Access Token)
export interface TokenPayload {
  sub: string;        // User ID
  exp: number;        // Expiration time
  iat: number;        // Issued at
  jti: string;        // JWT ID (dùng để blacklist/revocation)
  username: string;
  roles: string[];    // Danh sách tên roles nhúng trong token (nếu có)
  type: 'access' | 'refresh';
}

// 7. Login Credentials (Dữ liệu gửi lên Form)
export interface LoginCredentials {
  username: string;
  password: string;
  remember_me?: boolean;
}