import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Edit, X } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

// Import Tables đã refactor
import { WeftYarnTable } from "../tables/WeftYarnTable";
import { WarpSetupTable } from "../tables/WarpSetupTable";
import { WarpYarnTable } from "../tables/WarpYarnTable";

interface BOMSectionProps {
  design: any;
  onRefresh?: () => void;
}

export const BOMSection = ({ design }: BOMSectionProps) => {
  const [isEditing, setIsEditing] = useState(false);

  if (!design) return null;

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between py-4">
        <CardTitle className="text-lg">Định mức Nguyên liệu (BOM)</CardTitle>
        <div className="flex gap-2">
          {!isEditing ? (
            <Button variant="outline" size="sm" onClick={() => setIsEditing(true)}>
              <Edit className="w-4 h-4 mr-2" /> Chế độ chỉnh sửa
            </Button>
          ) : (
            <Button variant="ghost" size="sm" onClick={() => setIsEditing(false)}>
              <X className="w-4 h-4 mr-2" /> Thoát chỉnh sửa
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent>
        <Tabs defaultValue="warp_yarns" className="w-full">
          <TabsList className="grid w-full grid-cols-3 mb-4">
            <TabsTrigger value="warp_yarns">Sợi Dọc (Warp Yarns)</TabsTrigger>
            <TabsTrigger value="warp_setup">Mắc Sợi (Warp Setup)</TabsTrigger>
            <TabsTrigger value="weft_yarns">Sợi Ngang (Weft Yarns)</TabsTrigger>
          </TabsList>

          <TabsContent value="warp_yarns">
            <WarpYarnTable 
              designId={design.id} 
              data={design.warp_yarns || []} 
              isEditable={isEditing} 
            />
          </TabsContent>

          <TabsContent value="warp_setup">
            <WarpSetupTable 
              designId={design.id} 
              data={design.warp_setups || []} 
              isEditable={isEditing} 
            />
          </TabsContent>
          
          <TabsContent value="weft_yarns">
            <WeftYarnTable 
              designId={design.id} 
              data={design.weft_yarns || []} 
              isEditable={isEditing} 
            />
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
};