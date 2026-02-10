import axiosClient from '@/core/api/axiosClient';
import { User, Role } from '@/types/auth';
import { QueryParams } from '@/types/api';

const BASE_URL = '/users';

// Định nghĩa đúng cấu trúc trả về từ Backend (api.py)
export interface UserPaginationResponse {
  items: User[];
  total: number;
}

export const userApi = {
  /**
   * Lấy danh sách nhân sự (Phân trang, tìm kiếm, sắp xếp)
   * GET /users/
   * Trả về: { items: [], total: number }
   */
  getList: (params?: QueryParams) => {
    // Lưu ý: Backend trả về model UserPaginationResponse trực tiếp
    return axiosClient.get<UserPaginationResponse>(BASE_URL, {
      params,
    });
  },

  getDetail: (id: string) => {
    return axiosClient.get<User>(`${BASE_URL}/${id}`);
  },

  create: (data: Partial<User> & { password?: string; role_ids?: string[] }) => {
    return axiosClient.post<User>(BASE_URL, data);
  },

  update: (id: string, data: Partial<User> & { role_ids?: string[] }) => {
    return axiosClient.patch<User>(`${BASE_URL}/${id}`, data);
  },

  delete: (id: string) => {
    return axiosClient.delete<null>(`${BASE_URL}/${id}`);
  },

  getRoles: () => {
    return axiosClient.get<Role[]>('/roles/');
  },
};