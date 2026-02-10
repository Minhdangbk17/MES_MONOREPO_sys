import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { userApi } from '../api/userApi';
import { USER_KEYS } from './useUsers';
import { User } from '@/types/auth';

export const useUserMutations = () => {
  const queryClient = useQueryClient();

  const invalidateUsers = () => {
    queryClient.invalidateQueries({ queryKey: USER_KEYS.all });
  };

  // 1. Tạo mới
  const createUser = useMutation({
    mutationFn: (data: Partial<User> & { password?: string; role_ids?: string[] }) => 
      userApi.create(data),
    onSuccess: () => {
      toast.success('Tạo nhân sự thành công!');
      invalidateUsers();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Lỗi khi tạo nhân sự');
    },
  });

  // 2. Cập nhật
  const updateUser = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<User> & { role_ids?: string[] } }) => 
      userApi.update(id, data),
    onSuccess: () => {
      toast.success('Cập nhật thông tin thành công!');
      invalidateUsers();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Lỗi khi cập nhật');
    },
  });

  // 3. Xóa
  const deleteUser = useMutation({
    mutationFn: (id: string) => userApi.delete(id),
    onSuccess: () => {
      toast.success('Đã xóa nhân sự!');
      invalidateUsers();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Không thể xóa nhân sự này');
    },
  });

  return { createUser, updateUser, deleteUser };
};