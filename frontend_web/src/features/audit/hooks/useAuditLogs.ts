import { useQuery, keepPreviousData } from '@tanstack/react-query';
import axiosClient from '../../../core/api/axiosClient';
import { PaginatedResult, QueryParams } from '../../../types/api';

// Định nghĩa Interface cho Audit Log (Khớp với UUIDv7 Backend)
export interface AuditLog {
  id: string;
  action: 'CREATE' | 'UPDATE' | 'DELETE' | 'LOGIN' | 'EXPORT';
  actor_name: string;      // Tên người thực hiện
  actor_id: string;        // UUID user
  target_resource: string; // VD: 'users', 'production_order'
  target_id: string;       // UUID của đối tượng bị tác động
  old_values?: Record<string, any>; // JSON
  new_values?: Record<string, any>; // JSON
  ip_address?: string;
  created_at: string;      // ISO Date
}

export const AUDIT_KEYS = {
  list: (params: QueryParams) => ['audit-logs', params] as const,
};

export const useAuditLogs = (
  pageIndex: number,
  pageSize: number,
  filters?: {
    resource?: string;
    action?: string;
    dateFrom?: Date;
    dateTo?: Date;
  }
) => {
  return useQuery({
    queryKey: AUDIT_KEYS.list({ page: pageIndex, size: pageSize, ...filters }),
    queryFn: async () => {
      // Mapping filters sang params API
      const params: any = {
        skip: pageIndex * pageSize,
        limit: pageSize,
        sort_by: 'created_at',
        sort_desc: true, // Mặc định log mới nhất xem trước
      };

      if (filters?.resource) params.target_resource = filters.resource;
      if (filters?.action && filters.action !== 'ALL') params.action = filters.action;
      
      // Backend cần xử lý lọc theo range ngày (nếu có)
      if (filters?.dateFrom) params.start_date = filters.dateFrom.toISOString();
      if (filters?.dateTo) params.end_date = filters.dateTo.toISOString();

      const { data } = await axiosClient.get<PaginatedResult<AuditLog>>('/audit-logs/', { params });
      return data;
    },
    placeholderData: keepPreviousData,
  });
};