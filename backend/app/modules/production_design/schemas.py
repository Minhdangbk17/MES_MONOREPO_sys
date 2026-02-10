import re
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, ConfigDict
from .models import DesignStatus

# --- Base Schemas & Mixins ---

class IDSchema(BaseModel):
    id: uuid.UUID
    model_config = ConfigDict(from_attributes=True)

class AuditSchema(BaseModel):
    created_at: datetime
    updated_at: Optional[datetime]
    created_by: Optional[str]

# --- 1. BOM Schemas ---

class WarpYarnBase(BaseModel):
    yarn_type: str = Field(..., min_length=1)
    yarn_count: str
    weight: float = Field(..., ge=0, description="Trọng lượng phải >= 0")
    image_path: Optional[str] = None

class WarpYarnCreate(WarpYarnBase):
    pass

class WarpYarnRead(WarpYarnBase, IDSchema):
    pass

class WeftYarnBase(BaseModel):
    yarn_type: str = Field(..., min_length=1)
    yarn_count: str
    rappo: Optional[str] = None
    weight: float = Field(..., ge=0)

class WeftYarnCreate(WeftYarnBase):
    pass

class WeftYarnRead(WeftYarnBase, IDSchema):
    pass

class WarpSetupBase(BaseModel):
    material: str
    yarn_count: str
    total_yarns: int = Field(..., gt=0)
    rappo: Optional[str] = None
    image_path: Optional[str] = None

class WarpSetupCreate(WarpSetupBase):
    pass

class WarpSetupRead(WarpSetupBase, IDSchema):
    pass

# --- 2. Technical Schemas ---

class SizingChemicalBase(BaseModel):
    name: str
    norm: float = Field(..., ge=0)
    note: Optional[str] = None

class SizingRecipeBase(BaseModel):
    name: str
    qty: float = Field(..., ge=0)
    note: Optional[str] = None

class WarpSizingBase(BaseModel):
    fabric_width: float = Field(..., gt=0)
    water_volume: float = Field(..., ge=0)
    heating_method: Optional[str] = None
    concentration: float = Field(..., ge=0, le=100)

class WarpSizingCreate(WarpSizingBase):
    chemicals: List[SizingChemicalBase] = []
    recipes: List[SizingRecipeBase] = []

class WarpSizingRead(WarpSizingBase, IDSchema):
    chemicals: List["SizingChemicalRead"] = []
    recipes: List["SizingRecipeRead"] = []

class SizingChemicalRead(SizingChemicalBase, IDSchema): pass
class SizingRecipeRead(SizingRecipeBase, IDSchema): pass

class HeddleAdjustmentBase(BaseModel):
    content: str

class ReedHeddleBase(BaseModel):
    reed_count_cm: float = Field(..., gt=0)
    reed_count_inch: float
    reed_width: float = Field(..., gt=0)
    weave_type: str
    base_threading: Optional[str] = None
    edge_threading: Optional[str] = None
    num_frames: int = Field(..., ge=0)
    image_path: Optional[str] = None

class ReedHeddleCreate(ReedHeddleBase):
    adjustments: List[HeddleAdjustmentBase] = []

class ReedHeddleRead(ReedHeddleBase, IDSchema):
    adjustments: List["HeddleAdjustmentRead"] = []

class HeddleAdjustmentRead(HeddleAdjustmentBase, IDSchema): pass

class UtilityBase(BaseModel):
    technology_desc: Optional[str] = None
    compressed_air: float = 0
    air_conditioning: float = 0
    water: float = 0

class UtilityCreate(UtilityBase): pass
class UtilityRead(UtilityBase, IDSchema): pass

# --- 3. Quality Schemas ---

class RawFabricBase(BaseModel):
    total_warp_yarns: int
    width: float
    density_warp_cm: float
    density_weft_cm: float
    shrinkage_warp: float
    shrinkage_weft: float
    weight_gsm: float

class RawFabricCreate(RawFabricBase): pass
class RawFabricRead(RawFabricBase, IDSchema): pass

class FinishedFabricBase(BaseModel):
    width: float
    weight_gsm: float
    density_warp_cm: float
    density_weft_cm: float

class FinishedFabricCreate(FinishedFabricBase): pass
class FinishedFabricRead(FinishedFabricBase, IDSchema): pass

# --- 4. Main Production Design Schemas ---

class ProductionDesignBase(BaseModel):
    design_number: str
    item_name: str = Field(..., min_length=1)
    notes: Optional[str] = None
    files: Optional[Dict[str, Any]] = {}

    @field_validator('design_number')
    def validate_design_number(cls, v: str):
        # Yêu cầu số 4: Validation chặt chẽ tại Schema
        if not re.match(r'^[A-Za-z0-9_\-\/]+$', v):
            raise ValueError('Mã thiết kế chỉ được chứa chữ, số, gạch ngang, gạch dưới hoặc gạch chéo.')
        return v.upper()

class ProductionDesignCreate(ProductionDesignBase):
    # Khi tạo mới, ta chỉ cần Header. 
    # Các dữ liệu BOM/Tech có thể add sau hoặc gửi kèm tùy FE.
    pass

class ProductionDesignUpdate(BaseModel):
    design_number: Optional[str] = None
    item_name: Optional[str] = None
    status: Optional[DesignStatus] = None
    notes: Optional[str] = None
    files: Optional[Dict[str, Any]] = None

# Schema hiển thị Full (Cho màn hình chi tiết)
class ProductionDesignDetail(ProductionDesignBase, IDSchema, AuditSchema):
    version: int
    status: DesignStatus
    
    # Nested Relations
    warp_yarns: List[WarpYarnRead] = []
    weft_yarns: List[WeftYarnRead] = []
    warp_setups: List[WarpSetupRead] = []
    
    warp_sizing: Optional[WarpSizingRead] = None
    reed_heddle: Optional[ReedHeddleRead] = None
    utilities: Optional[UtilityRead] = None
    
    raw_fabric: Optional[RawFabricRead] = None
    finished_fabric: Optional[FinishedFabricRead] = None