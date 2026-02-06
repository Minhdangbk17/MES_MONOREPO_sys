import { create } from 'zustand';
import { AxiosError } from 'axios';
import axiosClient from '../core/api/axiosClient';
import { 
  User, 
  LoginCredentials, 
  LoginResponse, 
  UserPreferences 
} from '../types/auth';
import { ApiErrorResponse } from '../types/api';

// 1. Định nghĩa Interface cho State & Actions
interface AuthState {
  // State
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  permissions: string[]; // Danh sách quyền đã làm phẳng (vd: ['users:view', 'users:edit'])
  
  // Actions
  login: (credentials: LoginCredentials) => Promise<{ 
    success: boolean; 
    message?: string; 
    locked_until?: string 
  }>;
  logout: () => void;
  fetchMe: () => Promise<void>;
  hasPermission: (permission: string) => boolean;
  updatePreferences: (prefs: Partial<UserPreferences>) => Promise<void>;
}

// 2. Khởi tạo Store
export const useAuthStore = create<AuthState>((set, get) => ({
  // Initial State
  user: null,
  isAuthenticated: !!localStorage.getItem('access_token'),
  isLoading: false,
  permissions: [],

  // --- ACTION: LOGIN ---
  login: async ({ username, password }) => {
    set({ isLoading: true });
    try {
      // FastAPI OAuth2PasswordRequestForm yêu cầu form-urlencoded
      const formData = new URLSearchParams();
      formData.append('username', username);
      formData.append('password', password);

      const response = await axiosClient.post<LoginResponse>('/auth/login', formData, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
      });

      const { access_token, refresh_token, user } = response.data;

      // Lưu Token
      localStorage.setItem('access_token', access_token);
      localStorage.setItem('refresh_token', refresh_token);

      // Nếu API trả về luôn user, set luôn để đỡ phải gọi fetchMe
      if (user) {
        // Tái sử dụng logic tính toán quyền trong fetchMe (gọi nội bộ hoặc copy logic)
        // Ở đây ta set tạm, sau đó gọi fetchMe để đảm bảo đồng bộ logic permission
        set({ isAuthenticated: true });
        await get().fetchMe(); 
      } else {
         set({ isAuthenticated: true });
         await get().fetchMe();
      }

      set({ isLoading: false });
      return { success: true };

    } catch (error) {
      set({ isLoading: false, isAuthenticated: false });
      
      const err = error as AxiosError<ApiErrorResponse>;
      const data = err.response?.data;

      // Trả về chi tiết lỗi để UI hiển thị (đặc biệt là Locked Account)
      return { 
        success: false, 
        message: data?.message || "Đăng nhập thất bại",
        locked_until: data?.locked_until // Quan trọng: Truyền thời gian mở khóa xuống UI
      };
    }
  },

  // --- ACTION: LOGOUT ---
  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user_preferences');
    set({ 
      user: null, 
      isAuthenticated: false, 
      permissions: [] 
    });
    // Redirect sẽ được xử lý ở tầng View hoặc Interceptor
    window.location.href = '/login';
  },

  // --- ACTION: FETCH USER PROFILE & FLATTEN PERMISSIONS ---
  fetchMe: async () => {
    try {
      // Không set loading=true ở đây để tránh flicker màn hình khi F5
      const response = await axiosClient.get<User>('/auth/me'); // Hoặc /users/me tùy route backend
      const userData = response.data;

      // Logic: Làm phẳng (Flatten) mảng Permissions từ Roles
      // Input: User -> Roles[] -> Permissions[]
      // Output: String[] (['users:view', 'production:create'])
      const flattenedPermissions = new Set<string>();

      if (userData.roles) {
        userData.roles.forEach(role => {
          role.permissions.forEach(p => {
            if (p.name) flattenedPermissions.add(p.name);
          });
        });
      }

      // Logic: Superuser luôn có quyền tối cao
      if (userData.is_superuser) {
        flattenedPermissions.add('sys:admin_access');
      }

      // Logic: Cập nhật Preferences vào LocalStorage để đọc nhanh (nếu cần)
      if (userData.preferences) {
        localStorage.setItem('user_preferences', JSON.stringify(userData.preferences));
      }

      set({ 
        user: userData, 
        permissions: Array.from(flattenedPermissions),
        isAuthenticated: true 
      });

    } catch (error) {
      console.error("Lỗi tải thông tin user:", error);
      // Nếu token lỗi, interceptor đã lo logout. 
      // Ở đây chỉ handle trường hợp mạng lỗi nhẹ.
    }
  },

  // --- HELPER: CHECK PERMISSION ---
  hasPermission: (requiredPerm: string) => {
    const { permissions, user } = get();
    if (!user) return false;
    if (user.is_superuser) return true; // Admin chấp hết
    return permissions.includes(requiredPerm);
  },

  // --- ACTION: UPDATE PREFERENCES (Optimistic UI) ---
  updatePreferences: async (newPrefs) => {
    const { user } = get();
    if (!user) return;

    // 1. Cập nhật State ngay lập tức (Optimistic)
    const updatedUser = { 
      ...user, 
      preferences: { ...user.preferences, ...newPrefs } 
    };
    set({ user: updatedUser });

    try {
      // 2. Gọi API lưu xuống DB
      await axiosClient.patch('/users/me/preferences', newPrefs);
    } catch (error) {
      // 3. Nếu lỗi, revert lại state cũ (có thể implement nếu cần thiết)
      console.error("Lỗi đồng bộ preferences:", error);
    }
  }
}));