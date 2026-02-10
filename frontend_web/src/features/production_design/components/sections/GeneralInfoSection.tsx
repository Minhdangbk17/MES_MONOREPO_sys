import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Edit, Save, X } from "lucide-react";
import { designApi } from "../../api/designApi"; // <--- IMPORT MỚI

interface GeneralInfoSectionProps {
  design: any;
  onRefresh?: () => void;
}

export const GeneralInfoSection = ({ design, onRefresh }: GeneralInfoSectionProps) => {
  if (!design) return null;

  const [isEditing, setIsEditing] = useState(false);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    item_name: "",
    notes: ""
  });

  useEffect(() => {
    setFormData({
      item_name: design.item_name || design.name || "",
      notes: design.notes || ""
    });
  }, [design]);

  const handleSave = async () => {
    setLoading(true);
    try {
      // Dùng designApi thay vì service cũ
      await designApi.updateHeader(design.id, {
        item_name: formData.item_name,
        notes: formData.notes
      });
      setIsEditing(false);
      if (onRefresh) onRefresh();
    } catch (error) {
      console.error("Failed to update header", error);
      alert("Có lỗi xảy ra khi cập nhật thông tin.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Thông tin chung</CardTitle>
        {!isEditing ? (
          <Button variant="ghost" size="sm" onClick={() => setIsEditing(true)}>
            <Edit className="w-4 h-4 mr-2" /> Chỉnh sửa
          </Button>
        ) : (
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" onClick={() => setIsEditing(false)} disabled={loading}>
              <X className="w-4 h-4 mr-2" /> Hủy
            </Button>
            <Button size="sm" onClick={handleSave} disabled={loading}>
              <Save className="w-4 h-4 mr-2" /> Lưu
            </Button>
          </div>
        )}
      </CardHeader>
      <CardContent className="grid gap-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-1">
            <Label className="text-muted-foreground">Mã thiết kế</Label>
            <div className="font-medium text-lg">{design.design_number || design.code || "---"}</div>
          </div>
          
          <div className="space-y-1">
            <Label className="text-muted-foreground">Tên thiết kế</Label>
            {isEditing ? (
              <Input 
                value={formData.item_name} 
                onChange={(e) => setFormData({...formData, item_name: e.target.value})}
              />
            ) : (
              <div className="font-medium text-lg">{design.item_name || design.name || "---"}</div>
            )}
          </div>

          <div className="space-y-1">
            <Label className="text-muted-foreground">Trạng thái</Label>
            <div>
              <Badge variant={design.status === "active" ? "default" : "secondary"}>
                {design.status || "DRAFT"}
              </Badge>
            </div>
          </div>
        </div>
        
        <Separator />
        
        <div className="space-y-1">
          <Label className="text-muted-foreground">Ghi chú</Label>
          {isEditing ? (
            <textarea 
              className="flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
              value={formData.notes}
              onChange={(e) => setFormData({...formData, notes: e.target.value})}
            />
          ) : (
            <p className="text-sm text-gray-700 whitespace-pre-wrap">
              {design.notes || "Không có ghi chú"}
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  );
};