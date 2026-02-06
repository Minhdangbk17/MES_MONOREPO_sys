// src/modules/users/hooks/useUsers.ts
import { useQuery, keepPreviousData } from '@tanstack/react-query';
import axiosClient from '../../../core/api/axiosClient';
import { User } from '../../../types/auth';
import { QueryParams } from '../../../types/api';

// Định nghĩa lại Interface Response khớp với Backend mới
// Backend trả về: { items: List[UserResponse], total: int }
export interface UserPaginationResponse {
  items: User[];
  total: number;
}

// Key cho React Query cache
export const USER_KEYS = {
  all: ['users'] as const,
  list: (params: QueryParams & { sort_desc?: boolean }) => 
    [...USER_KEYS.all, 'list', params] as const,
};

/**
 * Hook lấy danh sách User có phân trang, lọc và sắp xếp
 * Đồng bộ với Backend API mới: GET /users/
 */
export const useUsers = (
  pageIndex: number, // Bắt đầu từ 0 (theo chuẩn TanStack Table)
  pageSize: number,
  searchTerm?: string,
  sorting?: { id: string; desc: boolean }[]
) => {
  // Xác định tham số sort hiện tại (nếu có)
  const sortField = sorting?.[0]?.id;
  const isSortDesc = sorting?.[0]?.desc;

  return useQuery({
    // Thêm sortField và isSortDesc vào queryKey để cache unique cho từng kiểu sort
    queryKey: USER_KEYS.list({ 
      page: pageIndex, 
      size: pageSize, 
      search: searchTerm, 
      sort_by: sortField,
      sort_desc: isSortDesc 
    }),
    
    queryFn: async () => {
      // 1. Chuẩn bị Params gửi lên Backend
      // Backend FastAPI (api.py) nhận: skip, limit, search, sort_by, sort_desc
      const params: any = {
        skip: pageIndex * pageSize, 
        limit: pageSize,
      };

      if (searchTerm) {
        params.search = searchTerm;
      }

      // Xử lý Sort
      if (sortField) {
        // Map tên trường nếu Frontend đặt khác Backend (Optional)
        // Ví dụ: Frontend 'username' -> Backend 'username' (OK)
        params.sort_by = sortField;
        params.sort_desc = isSortDesc; // Gửi boolean (true/false)
      } else {
        // Mặc định backend sort theo created_at desc, nhưng ta có thể gửi rõ ràng
        params.sort_by = 'created_at';
        params.sort_desc = true;
      }

      // 2. Gọi API
      // Response trả về sẽ có dạng: { items: [...], total: 100 }
      const { data } = await axiosClient.get<UserPaginationResponse>('/users/', { params });
      return data;
    },
    placeholderData: keepPreviousData, // UX: Giữ dữ liệu cũ trong khi fetch trang mới
    staleTime: 5000, // Cache dữ liệu trong 5 giây
  });
};