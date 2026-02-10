import axios, { 
  AxiosError, 
  AxiosResponse, 
  InternalAxiosRequestConfig,
  AxiosRequestConfig 
} from 'axios';
import { ApiErrorResponse } from '../../types/api';
import { LoginResponse } from '../../types/auth';

// Mở rộng Config để thêm cờ _retry (tránh lặp vô tận)
interface CustomAxiosRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

// 1. Cấu hình hằng số & Environment Variables
const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

const axiosClient = axios.create({
  baseURL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // Tăng lên 30s cho các tác vụ MES nặng
});

// 2. Biến trạng thái cho Token Rotation
let isRefreshing = false;
let failedQueue: Array<{
  resolve: (token: string) => void;
  reject: (error: any) => void;
}> = [];

/**
 * Đẩy các request bị lỗi 401 vào hàng đợi để xử lý sau khi có Token mới
 */
const processQueue = (error: any, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token as string);
    }
  });
  failedQueue = [];
};

/**
 * Xử lý Logout an toàn: Xóa mọi dấu vết và chuyển hướng
 */
const handleLogout = () => {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('user_preferences');
  
  // Chỉ redirect nếu chưa ở trang login để tránh lặp
  if (window.location.pathname !== '/login') {
    window.location.href = '/login?reason=session_expired';
  }
};

// =================================================================
// 3. REQUEST INTERCEPTOR: Gắn Token vào Header
// =================================================================
axiosClient.interceptors.request.use(
  (config: CustomAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// =================================================================
// 4. RESPONSE INTERCEPTOR: Xử lý Lỗi & Token Rotation
// =================================================================
axiosClient.interceptors.response.use(
  (response: AxiosResponse) => {
    // Trả về response nguyên bản (hoặc response.data tùy convention team)
    return response;
  },
  async (error: AxiosError<ApiErrorResponse>) => {
    const originalRequest = error.config as CustomAxiosRequestConfig;

    // A. Lỗi Mạng hoặc Server chết (Network Error)
    if (!error.response) {
      // Có thể tích hợp Toaster thông báo lỗi mạng ở đây
      return Promise.reject(error);
    }

    const { status, data } = error.response;

    // B. Xử lý Lỗi 401 (Unauthorized) - Token Hết Hạn
    if (status === 401 && !originalRequest._retry) {
      
      // [FIX] Nếu lỗi 401 xảy ra tại endpoint login, trả về lỗi ngay lập tức
      // (Không thử refresh token vì đây là lỗi sai mật khẩu/tài khoản)
      if (originalRequest.url?.includes('/auth/login')) {
        return Promise.reject(error);
      }

      // Nếu đang trong quá trình refresh, đưa request này vào hàng đợi
      if (isRefreshing) {
        return new Promise<string>((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then((token) => {
            if (originalRequest.headers) {
              originalRequest.headers.Authorization = `Bearer ${token}`;
            }
            return axiosClient(originalRequest);
          })
          .catch((err) => Promise.reject(err));
      }

      // Đánh dấu để không lặp lại request này nếu refresh thất bại
      originalRequest._retry = true;
      isRefreshing = true;

      const refreshToken = localStorage.getItem('refresh_token');

      // Nếu không có refresh token -> Buộc Logout ngay
      if (!refreshToken) {
        handleLogout();
        return Promise.reject(error);
      }

      try {
        // C. Gọi API Refresh Token
        // Lưu ý: Dùng instance axios gốc để tránh interceptor loop
        const response = await axios.post<LoginResponse>(`${baseURL}/auth/refresh`, {
          refresh_token: refreshToken,
        });

        const { access_token, refresh_token: newRefreshToken } = response.data;

        // Lưu cặp token mới (Rotation)
        localStorage.setItem('access_token', access_token);
        localStorage.setItem('refresh_token', newRefreshToken); // Rotation: Refresh token cũng đổi mới

        // Cập nhật header mặc định cho instance hiện tại
        axiosClient.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
        
        // Xử lý hàng đợi: Báo cho các request đang chờ biết là đã có token mới
        processQueue(null, access_token);

        // Thực hiện lại request ban đầu
        if (originalRequest.headers) {
          originalRequest.headers.Authorization = `Bearer ${access_token}`;
        }
        return axiosClient(originalRequest);

      } catch (refreshError: any) {
        // D. Xử lý khi Refresh Token cũng thất bại
        // Các trường hợp: Token hết hạn, Bị thu hồi, Phiên bản cũ (Force Logout)
        processQueue(refreshError, null);
        handleLogout();
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    // E. Xử lý Lỗi 403 (Forbidden) & Account Lockout
    if (status === 403) {
      // Kiểm tra xem có phải do tài khoản bị khóa không (Backend trả về locked_until)
      if (data?.locked_until) {
        console.error(`Tài khoản bị khóa đến: ${data.locked_until}`);
        // Ném lỗi kèm data để UI (Login Form) hiển thị đếm ngược
        return Promise.reject(error); 
      }
      
      // Nếu là lỗi phân quyền (User không đủ quyền truy cập Resource)
      if (data?.code === 'PERMISSION_DENIED') {
        // Có thể redirect về trang 403 hoặc để UI tự xử lý
      }
    }

    // F. Trả về lỗi mặc định cho các trường hợp khác (400, 404, 500)
    return Promise.reject(error);
  }
);

export default axiosClient;