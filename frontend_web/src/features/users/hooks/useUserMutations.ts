// src/modules/users/hooks/useUserMutations.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner'; // Hoặc thư viện toast bạn đang dùng
import axiosClient from '../../../core/api/axiosClient';
import { USER_KEYS } from './useUsers';

export const useUserMutations = () => {
  const queryClient = useQueryClient();

  // 1. API Tạo mới User
  const createUser = useMutation({
    mutationFn: async (formData: any) => {
      // Đảm bảo role_ids luôn là mảng
      const payload = {
        ...formData,
        role_ids: formData.role_ids || []
      };
      const { data } = await axiosClient.post('/users/', payload);
      return data;
    },
    onSuccess: () => {
      toast.success('Tạo nhân sự thành công!');
      // Refresh lại danh sách user sau khi thêm
      queryClient.invalidateQueries({ queryKey: USER_KEYS.all });
    },
    onError: (error: any) => {
      // Hiển thị lỗi từ backend trả về
      const msg = error?.response?.data?.detail || 'Lỗi khi tạo nhân sự';
      toast.error(msg);
    },
  });

  return { createUser };
};