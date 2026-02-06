/**
 * src/types/api.ts
 * Định nghĩa cấu trúc phản hồi chuẩn từ Backend FastAPI.
 */

// 1. Cấu trúc phản hồi cơ bản (Wrapper)
// Backend luôn trả về format này dù thành công hay thất bại (trừ lỗi 500 fatal)
export interface ApiResponse<T = unknown> {
  success: boolean;
  code: number | string; // HTTP Status hoặc Business Code (VD: 'AUTH_001')
  message: string;       // Thông báo cho người dùng
  data: T;               // Dữ liệu chính (Payload)
  
  // Dùng cho trường hợp lỗi Validation (Pydantic 422)
  details?: ValidationErrorDetail[]; 
  
  // Request ID để trace lỗi khi gặp sự cố (Backend nên trả về header hoặc body)
  request_id?: string;
}

// 2. Chi tiết lỗi Validation (Tương thích Pydantic)
export interface ValidationErrorDetail {
  loc: (string | number)[]; // Vị trí lỗi: ['body', 'email']
  msg: string;              // Nội dung lỗi: "value is not a valid email"
  type: string;             // Loại lỗi: "value_error.email"
}

// 3. Cấu trúc Phân trang (Pagination)
// Dùng cho các API list (Users, Logs, Products...)
export interface PaginatedResult<T> {
  items: T[];       // Danh sách bản ghi trang hiện tại
  total: number;    // Tổng số bản ghi trong DB
  page: number;     // Trang hiện tại
  size: number;     // Số bản ghi trên mỗi trang (limit)
  pages: number;    // Tổng số trang
  has_next: boolean;
  has_prev: boolean;
}

// 4. Params chuẩn cho Request lọc dữ liệu (Dùng cho TanStack Query)
export interface QueryParams {
  page?: number;
  size?: number;
  search?: string;           // Tìm kiếm chung
  sort_by?: string;          // Trường cần sort (VD: 'created_at')
  sort_desc?: boolean;       // true = DESC, false = ASC
  filters?: Record<string, string | number | boolean>; // Bộ lọc động
}

// 5. Định nghĩa lỗi API tùy chỉnh (Dùng để ném lỗi trong Axios Interceptor)
export interface ApiErrorResponse {
  status: number;
  code: string;     // VD: 'TOKEN_EXPIRED', 'ACCOUNT_LOCKED'
  message: string;
  details?: ValidationErrorDetail[];
  locked_until?: string; // Quan trọng: Thời gian mở khóa (nếu bị lock)
}