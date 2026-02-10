import { useQuery, keepPreviousData } from '@tanstack/react-query';
import { userApi, UserPaginationResponse } from '../api/userApi';
import { QueryParams } from '@/types/api';

export const USER_KEYS = {
  all: ['users'] as const,
  list: (params: QueryParams) => [...USER_KEYS.all, 'list', params] as const,
  roles: ['roles'] as const,
};

export const useUsers = (
  pageIndex: number,
  pageSize: number,
  searchTerm?: string,
  sorting?: { id: string; desc: boolean }[]
) => {
  const sortField = sorting?.[0]?.id;
  const isSortDesc = sorting?.[0]?.desc;

  const params: QueryParams = {
    // Backend Pydantic có thể dùng skip/limit hoặc page/size. 
    // Dựa vào api.py: skip, limit. Frontend phải tính toán.
    // Nếu api.py dùng skip/limit:
    skip: pageIndex * pageSize,
    limit: pageSize,
    
    // Nếu api.py có hỗ trợ search, sort_by, sort_desc
    search: searchTerm,
    sort_by: sortField,
    sort_desc: isSortDesc
  };

  return useQuery<UserPaginationResponse>({
    queryKey: USER_KEYS.list(params),
    queryFn: async () => {
      // axiosClient thường trả về object response. data nằm trong response.data
      const response = await userApi.getList(params);
      return response.data; 
    },
    placeholderData: keepPreviousData,
    staleTime: 5000, 
  });
};

export const useRoles = () => {
  return useQuery({
    queryKey: USER_KEYS.roles,
    queryFn: async () => {
      const response = await userApi.getRoles();
      return response.data;
    },
    staleTime: 1000 * 60 * 5, 
  });
};