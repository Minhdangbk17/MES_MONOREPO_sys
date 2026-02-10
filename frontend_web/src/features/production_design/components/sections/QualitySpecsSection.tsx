import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Edit, Save, X } from "lucide-react";
import { toast } from "sonner";
import { useDesignMutations } from "../../hooks/useProductionDesign";

interface QualitySpecsSectionProps {
  design: any;
  onRefresh?: () => void;
}

export const QualitySpecsSection = ({ design }: QualitySpecsSectionProps) => {
  const { updateQuality } = useDesignMutations();
  const [isEditing, setIsEditing] = useState(false);

  const [raw, setRaw] = useState<any>({});
  const [finished, setFinished] = useState<any>({});

  useEffect(() => {
    setRaw(design?.raw_fabric || {});
    setFinished(design?.finished_fabric || {});
  }, [design, isEditing]);

  const handleSave = () => {
    const payload = {
      raw_fabric: {
        ...raw,
        density_warp: Number(raw.density_warp) || 0,
        density_weft: Number(raw.density_weft) || 0,
        weight_gsm: Number(raw.weight_gsm) || 0
      },
      finished_fabric: {
        ...finished,
        weight_gsm: Number(finished.weight_gsm) || 0,
        shrinkage: Number(finished.shrinkage) || 0
      }
    };

    updateQuality.mutate(
      { id: design.id, data: payload },
      {
        onSuccess: () => {
          toast.success("Cập nhật thông số chất lượng thành công");
          setIsEditing(false);
        },
        onError: () => toast.error("Lỗi khi cập nhật")
      }
    );
  };

  if (!design) return null;
  
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between py-4">
        <CardTitle className="text-lg">Thông số Chất lượng (Quality Specs)</CardTitle>
        {!isEditing ? (
          <Button variant="outline" size="sm" onClick={() => setIsEditing(true)}>
            <Edit className="w-4 h-4 mr-2" /> Chỉnh sửa
          </Button>
        ) : (
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" onClick={() => setIsEditing(false)}>
              <X className="w-4 h-4 mr-2" /> Hủy
            </Button>
            <Button size="sm" onClick={handleSave} disabled={updateQuality.isPending}>
              <Save className="w-4 h-4 mr-2" /> Lưu
            </Button>
          </div>
        )}
      </CardHeader>
      <CardContent className="grid md:grid-cols-2 gap-6">

        {/* --- VẢI MỘC (RAW) --- */}
        <div className="space-y-3 border p-4 rounded-md">
          <h3 className="font-semibold text-sm uppercase text-primary">Vải mộc (Greige)</h3>
           <div className="grid grid-cols-2 gap-2 text-sm items-center">
             <Label className="text-muted-foreground">Mật độ Dọc:</Label>
             {isEditing ? (
               <Input 
                 type="number"
                 value={raw.density_warp?.toString() || ""} 
                 onChange={(e) => setRaw({...raw, density_warp: e.target.value})} 
                 className="h-8"
               />
             ) : (
               <span>{raw.density_warp || "---"} sợi/cm</span>
             )}

             <Label className="text-muted-foreground">Mật độ Ngang:</Label>
             {isEditing ? (
               <Input 
                 type="number"
                 value={raw.density_weft?.toString() || ""} 
                 onChange={(e) => setRaw({...raw, density_weft: e.target.value})} 
                 className="h-8"
               />
             ) : (
               <span>{raw.density_weft || "---"} sợi/cm</span>
             )}

             <Label className="text-muted-foreground">Khổ vải:</Label>
             {isEditing ? (
               <Input 
                 value={raw.width || ""} 
                 onChange={(e) => setRaw({...raw, width: e.target.value})} 
                 className="h-8"
               />
             ) : (
               <span>{raw.width ? `${raw.width} cm` : "---"}</span>
             )}
          </div>
        </div>

        {/* --- THÀNH PHẨM (FINISHED) --- */}
        <div className="space-y-3 border p-4 rounded-md bg-muted/20">
          <h3 className="font-semibold text-sm uppercase">Thành phẩm (Finished)</h3>
           <div className="grid grid-cols-2 gap-2 text-sm items-center">
             <Label className="text-muted-foreground">Trọng lượng:</Label>
             {isEditing ? (
               <div className="flex items-center gap-1">
                 <Input 
                   type="number"
                   value={finished.weight_gsm?.toString() || ""} 
                   onChange={(e) => setFinished({...finished, weight_gsm: e.target.value})} 
                   className="h-8"
                 />
                 <span className="text-xs text-muted-foreground">GSM</span>
               </div>
             ) : (
               <span>{finished.weight_gsm ? `${finished.weight_gsm} GSM` : "---"}</span>
             )}
             
             <Label className="text-muted-foreground">Độ co:</Label>
             {isEditing ? (
               <div className="flex items-center gap-1">
                 <Input 
                   type="number"
                   value={finished.shrinkage?.toString() || ""} 
                   onChange={(e) => setFinished({...finished, shrinkage: e.target.value})} 
                   className="h-8"
                 />
                 <span className="text-xs text-muted-foreground">%</span>
               </div>
             ) : (
               <span>{finished.shrinkage ? `${finished.shrinkage}%` : "---"}</span>
             )}
           </div>
        </div>
      </CardContent>
    </Card>
  );
};