import { 
  useQuery, 
  useMutation, 
  useQueryClient, 
  keepPreviousData 
} from '@tanstack/react-query';
import { designApi, DesignPaginationResponse } from '../api/designApi';
import { 
  DesignQueryParams, 
  CreateDesignDTO, 
  UpdateDesignHeaderDTO, 
  UpdateBOMDTO, 
  UpdateTechnicalDTO, 
  UpdateQualityDTO 
} from '../types';

// =============================================================================
// 1. QUERY KEYS
// =============================================================================
export const designKeys = {
  all: ['production-designs'] as const,
  lists: () => [...designKeys.all, 'list'] as const,
  list: (params: DesignQueryParams) => [...designKeys.lists(), { ...params }] as const,
  details: () => [...designKeys.all, 'detail'] as const,
  detail: (id: string) => [...designKeys.details(), id] as const,
};

// =============================================================================
// 2. QUERIES (GET DATA)
// =============================================================================

export const useDesignList = (params: DesignQueryParams) => {
  return useQuery<DesignPaginationResponse>({
    queryKey: designKeys.list(params),
    queryFn: async () => {
      // [FIX] Lấy data từ response của axios
      const response = await designApi.getList(params);
      return response.data; 
    },
    placeholderData: keepPreviousData, 
    staleTime: 1000 * 60 * 1, 
  });
};

export const useDesignDetail = (id: string) => {
  return useQuery({
    queryKey: designKeys.detail(id),
    queryFn: async () => {
      const response = await designApi.getDetail(id);
      return response.data;
    },
    enabled: !!id, 
    staleTime: 1000 * 30, 
  });
};

// =============================================================================
// 3. MUTATIONS (CREATE / UPDATE / DELETE)
// =============================================================================

export const useDesignMutations = () => {
  const queryClient = useQueryClient();

  const invalidateDesign = (id?: string) => {
    queryClient.invalidateQueries({ queryKey: designKeys.lists() }); 
    if (id) {
      queryClient.invalidateQueries({ queryKey: designKeys.detail(id) });
    }
  };

  const createDesign = useMutation({
    mutationFn: (data: CreateDesignDTO) => designApi.create(data),
    onSuccess: () => invalidateDesign(),
  });

  const updateHeader = useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateDesignHeaderDTO }) => 
      designApi.updateHeader(id, data),
    onSuccess: (_, variables) => invalidateDesign(variables.id),
  });

  const updateBOM = useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateBOMDTO }) => 
      designApi.updateBOM(id, data),
    onSuccess: (_, variables) => invalidateDesign(variables.id),
  });

  const updateTechnical = useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateTechnicalDTO }) => 
      designApi.updateTechnical(id, data),
    onSuccess: (_, variables) => invalidateDesign(variables.id),
  });

  const updateQuality = useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateQualityDTO }) => 
      designApi.updateQuality(id, data),
    onSuccess: (_, variables) => invalidateDesign(variables.id),
  });

  const createVersion = useMutation({
    mutationFn: (id: string) => designApi.createVersion(id),
    onSuccess: () => invalidateDesign(),
  });

  const deleteDesign = useMutation({
    mutationFn: (id: string) => designApi.delete(id),
    onSuccess: () => invalidateDesign(),
  });

  return {
    createDesign,
    updateHeader,
    updateBOM,
    updateTechnical,
    updateQuality,
    createVersion,
    deleteDesign,
  };
};