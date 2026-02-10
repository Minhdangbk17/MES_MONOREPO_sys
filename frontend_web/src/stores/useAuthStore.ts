import { create } from 'zustand';
import axios from 'axios'; // <--- DÙNG AXIOS GỐC, KHÔNG DÙNG AXIOSCLIENT
import axiosClient from '@/core/api/axiosClient'; // Vẫn dùng cái này cho các hàm khác (fetchMe)
import { User, LoginResponse } from '@/types/auth'; // Hoặc đường dẫn type của bạn

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  permissions: string[];
  login: (credentials: { username: string; password: string }) => Promise<{ success: boolean; message?: string }>;
  logout: () => void;
  fetchMe: () => Promise<void>;
  hasPermission: (permission: string) => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  isAuthenticated: !!localStorage.getItem('access_token'),
  isLoading: false,
  permissions: [],

  // --- ACTION: LOGIN (DÙNG AXIOS SẠCH) ---
  login: async ({ username, password }) => {
    set({ isLoading: true });
    
    // 1. Xóa sạch token cũ để tránh rủi ro
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');

    try {
      // 2. Chuẩn bị Form Data (OAuth2 Standard)
      const formData = new URLSearchParams();
      formData.append('username', (username || '').trim());
      formData.append('password', (password || '').trim());
      formData.append('grant_type', 'password'); // Thêm grant_type để đảm bảo chuẩn OAuth2

      // 3. GỌI TRỰC TIẾP AXIOS (Bỏ qua Interceptor của axiosClient)
      // [FIX] Chuyển formData sang string và set header thủ công để đảm bảo backend nhận đúng format
      const response = await axios.create().post<LoginResponse>('/api/v1/auth/login', formData.toString(), {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded'
        }
      });

      const { access_token, refresh_token } = response.data;

      // 4. Lưu Token mới
      localStorage.setItem('access_token', access_token);
      localStorage.setItem('refresh_token', refresh_token);

      set({ isAuthenticated: true });

      // 5. Tải thông tin User (Lúc này mới dùng axiosClient vì đã có token)
      await get().fetchMe();

      set({ isLoading: false });
      return { success: true };

    } catch (error: any) {
      set({ isLoading: false, isAuthenticated: false });
      
      const msg = error.response?.data?.detail || "Tên đăng nhập hoặc mật khẩu không đúng";
      console.error("Login Error Details:", error.response?.data || error);
      
      return { success: false, message: msg };
    }
  },

  // --- ACTION: LOGOUT ---
  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    set({ user: null, isAuthenticated: false, permissions: [] });
    window.location.href = '/login';
  },

  // --- ACTION: FETCH ME (Vẫn dùng axiosClient để tận dụng Interceptor gửi token) ---
  fetchMe: async () => {
    try {
      const response = await axiosClient.get<User>('/auth/me');
      const userData = response.data;
      
      // Logic làm phẳng quyền (Flatten Permissions)
      const perms = new Set<string>();
      if (userData.is_superuser) perms.add('all');
      
      if (userData.roles) {
        userData.roles.forEach((r: any) => {
           if (r.permissions) {
             r.permissions.forEach((p: any) => perms.add(typeof p === 'string' ? p : p.code));
           }
        });
      }
      
      set({ 
        user: userData, 
        permissions: Array.from(perms),
        isAuthenticated: true 
      });
    } catch (error) {
      console.error("Fetch profile failed:", error);
      // Không logout ở đây để tránh lặp vô tận, để interceptor lo
    }
  },

  hasPermission: (perm: string) => {
    const { permissions, user } = get();
    if (user?.is_superuser) return true;
    return permissions.includes(perm);
  }
}));