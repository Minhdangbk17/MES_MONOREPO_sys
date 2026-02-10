// src/features/production_design/types/index.ts
import { QueryParams } from '@/types/api';

// =============================================================================
// 1. ENUMS & CONSTANTS
// =============================================================================

export type DesignStatus = 'draft' | 'pending' | 'approved' | 'archived';

export const DesignStatusLabel: Record<DesignStatus, string> = {
  draft: 'Bản nháp',
  pending: 'Chờ duyệt',
  approved: 'Đã ban hành',
  archived: 'Lưu trữ',
};

export const DesignStatusColor: Record<DesignStatus, "default" | "secondary" | "destructive" | "outline" | "success" | "warning"> = {
  draft: 'secondary',
  pending: 'warning',
  approved: 'success',
  archived: 'destructive',
};

// =============================================================================
// 2. SUB-ENTITIES (BOM, TECH, QUALITY)
// =============================================================================

export interface WarpYarn {
  id?: string;
  yarn_type: string;
  yarn_count: string;
  weight: number;
  image_path?: string | null;
}

export interface WeftYarn {
  id?: string;
  yarn_type: string;
  yarn_count: string;
  rappo?: string | null;
  weight: number;
}

export interface WarpSetup {
  id?: string;
  material: string;
  yarn_count: string;
  total_yarns: number;
  rappo?: string | null;
  image_path?: string | null;
}

// --- Technical: Hồ Sợi ---

export interface SizingChemical {
  id?: string;
  name: string;
  norm: number;
  note?: string | null;
}

export interface SizingRecipe {
  id?: string;
  name: string;
  qty: number;
  note?: string | null;
}

export interface WarpSizing {
  id?: string;
  fabric_width: number;
  water_volume: number;
  heating_method?: string | null;
  concentration: number;
  chemicals: SizingChemical[];
  recipes: SizingRecipe[];
}

// --- Technical: Go Lược ---

export interface HeddleAdjustment {
  id?: string;
  content: string;
}

export interface ReedHeddle {
  id?: string;
  reed_count_cm: number;
  reed_count_inch: number;
  reed_width: number;
  weave_type: string;
  base_threading?: string | null;
  edge_threading?: string | null;
  num_frames: number;
  image_path?: string | null;
  adjustments: HeddleAdjustment[];
}

// --- Quality: Thông số vải ---

export interface RawFabric {
  id?: string;
  total_warp_yarns: number;
  width: number;
  density_warp_cm: number;
  density_weft_cm: number;
  shrinkage_warp: number;
  shrinkage_weft: number;
  weight_gsm: number;
}

export interface FinishedFabric {
  id?: string;
  width: number;
  weight_gsm: number;
  density_warp_cm: number;
  density_weft_cm: number;
}

// --- Phụ trợ ---
export interface UtilityConsumption {
    id?: string;
    technology_desc?: string | null;
    compressed_air: number;
    air_conditioning: number;
    water: number;
}

// =============================================================================
// 3. MAIN ENTITIES
// =============================================================================

export interface ProductionDesignListItem {
  id: string;
  design_number: string;
  version: number;
  status: DesignStatus;
  item_name: string;
  created_at: string;
  updated_at?: string;
  created_by?: string;
}

export interface ProductionDesignDetail extends ProductionDesignListItem {
  notes?: string | null;
  files?: {
    sizing_path?: string;
    tech_path?: string;
    [key: string]: any;
  };
  
  warp_yarns: WarpYarn[];
  weft_yarns: WeftYarn[];
  warp_setups: WarpSetup[];
  
  warp_sizing?: WarpSizing | null;
  reed_heddle?: ReedHeddle | null;
  utilities?: UtilityConsumption | null;
  
  raw_fabric?: RawFabric | null;
  finished_fabric?: FinishedFabric | null;
}

// =============================================================================
// 4. DTOs (Data Transfer Objects)
// =============================================================================

export interface DesignQueryParams extends QueryParams {
  status?: DesignStatus;
  from_date?: string;
  to_date?: string;
}

export interface CreateDesignDTO {
  design_number: string;
  item_name: string;
  notes?: string;
}

export interface UpdateDesignHeaderDTO {
  design_number?: string;
  item_name?: string;
  notes?: string;
  status?: DesignStatus;
  files?: Record<string, any>;
}

export interface UpdateBOMDTO {
  warp_yarns?: WarpYarn[];
  weft_yarns?: WeftYarn[];
  warp_setups?: WarpSetup[];
}

export interface UpdateTechnicalDTO {
  sizing?: WarpSizing;
  reed_heddle?: ReedHeddle;
}

export interface UpdateQualityDTO {
  raw_fabric?: RawFabric;
  finished_fabric?: FinishedFabric;
}