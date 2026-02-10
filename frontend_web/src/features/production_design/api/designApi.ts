// src/features/production_design/api/designApi.ts

import axiosClient from '@/core/api/axiosClient';
import { 
  ProductionDesignListItem, 
  ProductionDesignDetail, 
  CreateDesignDTO, 
  UpdateDesignHeaderDTO, 
  UpdateBOMDTO, 
  UpdateTechnicalDTO, 
  UpdateQualityDTO,
  DesignQueryParams
} from '../types';

const BASE_URL = '/production-designs';

// [FIX] Định nghĩa đúng cấu trúc trả về từ Backend (Phân trang phẳng)
export interface DesignPaginationResponse {
  items: ProductionDesignListItem[];
  total: number;
}

export const designApi = {
  // ===========================================================================
  // 1. CORE CRUD
  // ===========================================================================

  getList: (params?: DesignQueryParams) => {
    // Backend trả về { items: [], total: ... }
    return axiosClient.get<DesignPaginationResponse>(BASE_URL, { 
      params 
    });
  },

  getDetail: (id: string) => {
    return axiosClient.get<ProductionDesignDetail>(`${BASE_URL}/${id}`);
  },

  create: (data: CreateDesignDTO) => {
    return axiosClient.post<ProductionDesignDetail>(BASE_URL, data);
  },

  updateHeader: (id: string, data: UpdateDesignHeaderDTO) => {
    return axiosClient.patch<ProductionDesignDetail>(`${BASE_URL}/${id}`, data);
  },

  delete: (id: string) => {
    return axiosClient.delete<null>(`${BASE_URL}/${id}`);
  },

  // ===========================================================================
  // 2. DOMAIN SPECIFIC UPDATES
  // ===========================================================================

  updateBOM: (id: string, data: UpdateBOMDTO) => {
    return axiosClient.put<null>(`${BASE_URL}/${id}/bom`, data);
  },

  updateTechnical: (id: string, data: UpdateTechnicalDTO) => {
    return axiosClient.put<null>(`${BASE_URL}/${id}/technical`, data);
  },

  updateQuality: (id: string, data: UpdateQualityDTO) => {
    return axiosClient.put<null>(`${BASE_URL}/${id}/quality`, data);
  },

  // ===========================================================================
  // 3. ADVANCED (Versioning & History)
  // ===========================================================================

  createVersion: (id: string) => {
    return axiosClient.post<ProductionDesignDetail>(`${BASE_URL}/${id}/version`);
  },

  getHistory: (id: string) => {
    return axiosClient.get<any[]>(`${BASE_URL}/${id}/history`);
  }
};