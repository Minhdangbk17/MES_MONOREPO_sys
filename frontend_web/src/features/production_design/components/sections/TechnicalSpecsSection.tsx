import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Edit, Save, X } from "lucide-react";
import { toast } from "sonner";
import { useDesignMutations } from "../../hooks/useProductionDesign";

interface TechnicalSpecsSectionProps {
  design: any;
  onRefresh?: () => void; // Giữ lại để tương thích, dù React Query tự refresh
}

export const TechnicalSpecsSection = ({ design }: TechnicalSpecsSectionProps) => {
  const { updateTechnical } = useDesignMutations();
  const [isEditing, setIsEditing] = useState(false);

  // State lưu trữ dạng chuỗi hoặc số để nhập liệu mượt mà
  const [sizing, setSizing] = useState<any>({});
  const [reed, setReed] = useState<any>({});

  useEffect(() => {
    setSizing(design?.sizing || {});
    setReed(design?.reed_heddle || {});
  }, [design, isEditing]);

  const handleSave = () => {
    // Convert dữ liệu sang số chuẩn trước khi gửi
    const payload = {
      sizing: {
        ...sizing,
        temperature: Number(sizing.temperature) || 0,
        pressure: Number(sizing.pressure) || 0,
        speed: Number(sizing.speed) || 0
      },
      reed_heddle: {
        ...reed,
        heddle_count: Number(reed.heddle_count) || 0
      }
    };

    updateTechnical.mutate(
      { id: design.id, data: payload },
      {
        onSuccess: () => {
          toast.success("Cập nhật thông số kỹ thuật thành công");
          setIsEditing(false);
        },
        onError: () => toast.error("Lỗi khi cập nhật thông số kỹ thuật")
      }
    );
  };

  if (!design) return null;

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between py-4">
        <CardTitle className="text-lg">Thông số Kỹ thuật (Technical Specs)</CardTitle>
        {!isEditing ? (
          <Button variant="outline" size="sm" onClick={() => setIsEditing(true)}>
            <Edit className="w-4 h-4 mr-2" /> Chỉnh sửa
          </Button>
        ) : (
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" onClick={() => setIsEditing(false)}>
              <X className="w-4 h-4 mr-2" /> Hủy
            </Button>
            <Button size="sm" onClick={handleSave} disabled={updateTechnical.isPending}>
              <Save className="w-4 h-4 mr-2" /> Lưu
            </Button>
          </div>
        )}
      </CardHeader>
      <CardContent className="grid md:grid-cols-2 gap-6">
        
        {/* --- HỒ SỢI (SIZING) --- */}
        <div className="space-y-3 border p-4 rounded-md bg-muted/20">
          <h3 className="font-semibold text-sm uppercase text-primary">Hồ sợi (Sizing)</h3>
           <div className="grid grid-cols-2 gap-2 text-sm items-center">
             <Label className="text-muted-foreground">Hóa chất:</Label>
             {isEditing ? (
               <Input 
                 value={sizing.chemical_recipe || ""} 
                 onChange={(e) => setSizing({...sizing, chemical_recipe: e.target.value})} 
                 className="h-8"
               />
             ) : (
               <span>{sizing.chemical_recipe || "---"}</span>
             )}

             <Label className="text-muted-foreground">Nhiệt độ:</Label>
             {isEditing ? (
               <div className="flex items-center gap-1">
                 <Input 
                   type="number"
                   value={sizing.temperature?.toString() || ""} 
                   onChange={(e) => setSizing({...sizing, temperature: e.target.value})} 
                   className="h-8"
                 />
                 <span className="text-xs text-muted-foreground">°C</span>
               </div>
             ) : (
               <span>{sizing.temperature ? `${sizing.temperature}°C` : "---"}</span>
             )}
             
             <Label className="text-muted-foreground">Tốc độ:</Label>
             {isEditing ? (
               <div className="flex items-center gap-1">
                 <Input 
                   type="number"
                   value={sizing.speed?.toString() || ""} 
                   onChange={(e) => setSizing({...sizing, speed: e.target.value})} 
                   className="h-8"
                 />
                 <span className="text-xs text-muted-foreground">m/p</span>
               </div>
             ) : (
               <span>{sizing.speed ? `${sizing.speed} m/phút` : "---"}</span>
             )}
          </div>
        </div>

        {/* --- GO LƯỢC (REED/HEDDLE) --- */}
        <div className="space-y-3 border p-4 rounded-md">
          <h3 className="font-semibold text-sm uppercase text-primary">Go lược (Reed/Heddle)</h3>
           <div className="grid grid-cols-2 gap-2 text-sm items-center">
             <Label className="text-muted-foreground">Khổ lược:</Label>
             {isEditing ? (
               <Input 
                 value={reed.reed_width || ""} 
                 onChange={(e) => setReed({...reed, reed_width: e.target.value})} 
                 className="h-8"
               />
             ) : (
               <span>{reed.reed_width || "---"}</span>
             )}

             <Label className="text-muted-foreground">Số go:</Label>
             {isEditing ? (
               <Input 
                 type="number"
                 value={reed.heddle_count?.toString() || ""} 
                 onChange={(e) => setReed({...reed, heddle_count: e.target.value})} 
                 className="h-8"
               />
             ) : (
               <span>{reed.heddle_count || "---"}</span>
             )}

             <Label className="text-muted-foreground">Cách mắc:</Label>
             {isEditing ? (
               <Input 
                 value={reed.drawing_in_method || ""} 
                 onChange={(e) => setReed({...reed, drawing_in_method: e.target.value})} 
                 className="h-8"
               />
             ) : (
               <span>{reed.drawing_in_method || "---"}</span>
             )}
           </div>
        </div>
      </CardContent>
    </Card>
  );
};