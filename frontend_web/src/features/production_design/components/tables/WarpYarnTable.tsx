import React, { useState, useEffect } from 'react';
import { useDesignMutations } from '../../hooks/useProductionDesign';
import { WarpYarn } from '../../types';

// UI Components
import { 
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow 
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Plus, Trash2, Save, X, ImageIcon } from 'lucide-react';
import { toast } from 'sonner';

interface WarpYarnTableProps {
  designId: string;
  data: WarpYarn[];
  isEditable: boolean;
}

// Mở rộng type để hỗ trợ tempId cho UI (tránh lỗi key trùng khi thêm mới)
type UIWarpYarn = WarpYarn & { tempId?: string };

export const WarpYarnTable: React.FC<WarpYarnTableProps> = ({ 
  designId, 
  data, 
  isEditable 
}) => {
  const { updateBOM } = useDesignMutations();
  
  // Local State để quản lý danh sách dòng
  const [rows, setRows] = useState<UIWarpYarn[]>([]);
  const [isDirty, setIsDirty] = useState(false);

  // Sync props to state (chỉ khi data thay đổi từ server)
  useEffect(() => {
    // Gán tempId nếu chưa có
    setRows(data.map(item => ({ ...item, tempId: item.id || crypto.randomUUID() })));
    setIsDirty(false);
  }, [data]);

  // --- ACTIONS ---

  const handleAddRow = () => {
    const newRow: UIWarpYarn = {
      tempId: crypto.randomUUID(), // Key duy nhất cho React
      yarn_type: '',
      yarn_count: '',
      weight: 0,
      image_path: null
    };
    setRows([...rows, newRow]);
    setIsDirty(true);
  };

  const handleRemoveRow = (index: number) => {
    const newRows = [...rows];
    newRows.splice(index, 1);
    setRows(newRows);
    setIsDirty(true);
  };

  const handleChange = (index: number, field: keyof WarpYarn, value: any) => {
    const newRows = [...rows];
    // @ts-ignore
    newRows[index][field] = value;
    setRows(newRows);
    setIsDirty(true);
  };

  const handleSave = () => {
    // Validate cơ bản
    // Chuyển đổi weight về số khi check validate
    const isValid = rows.every(r => r.yarn_type && (Number(r.weight) >= 0));
    if (!isValid) {
      toast.error("Vui lòng điền đầy đủ Loại sợi và Trọng lượng hợp lệ.");
      return;
    }

    // Convert dữ liệu trước khi gửi đi (loại bỏ tempId và ép kiểu số)
    const payload = {
        warp_yarns: rows.map(({ tempId, ...rest }) => ({
            ...rest,
            weight: Number(rest.weight) || 0
        }))
    };

    updateBOM.mutate({
      id: designId,
      data: payload // Chỉ gửi warp_yarns
    }, {
      onSuccess: () => {
        toast.success("Đã lưu định mức Sợi Dọc thành công!");
        setIsDirty(false);
      },
      onError: (err) => {
        toast.error("Lỗi khi lưu: " + (err as any).message || "Lỗi không xác định");
      }
    });
  };

  const handleCancel = () => {
    // Reset về data gốc
    setRows(data.map(item => ({ ...item, tempId: item.id || crypto.randomUUID() })));
    setIsDirty(false);
  };

  // --- RENDER ---
  
  // Tính tổng trọng lượng để hiển thị footer
  const totalWeight = rows.reduce((sum, item) => sum + (Number(item.weight) || 0), 0);

  return (
    <div className="space-y-4">
      <div className="border rounded-md">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50">
              <TableHead className="w-[50px]">STT</TableHead>
              <TableHead className="min-w-[200px]">Loại Sợi (Yarn Type)</TableHead>
              <TableHead className="w-[150px]">Chi số (Count)</TableHead>
              <TableHead className="w-[150px] text-right">Trọng lượng (kg)</TableHead>
              <TableHead className="w-[100px] text-center">Hình ảnh</TableHead>
              {isEditable && <TableHead className="w-[80px] text-center"></TableHead>}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="h-24 text-center text-muted-foreground">
                  Chưa có dữ liệu sợi dọc. Bấm "Thêm dòng" để bắt đầu.
                </TableCell>
              </TableRow>
            ) : (
              rows.map((row, index) => (
                <TableRow key={row.tempId || row.id}>
                  <TableCell className="text-center">{index + 1}</TableCell>
                  <TableCell>
                    {isEditable ? (
                      <Input 
                        value={row.yarn_type} 
                        onChange={(e) => handleChange(index, 'yarn_type', e.target.value)}
                        placeholder="VD: PE/Cotton 40s"
                        className="h-8"
                      />
                    ) : (
                      <span className="font-medium">{row.yarn_type}</span>
                    )}
                  </TableCell>
                  <TableCell>
                    {isEditable ? (
                      <Input 
                        value={row.yarn_count} 
                        onChange={(e) => handleChange(index, 'yarn_count', e.target.value)}
                        placeholder="VD: 40s"
                        className="h-8"
                      />
                    ) : (
                      <span>{row.yarn_count}</span>
                    )}
                  </TableCell>
                  <TableCell className="text-right">
                    {isEditable ? (
                      <Input 
                        type="number"
                        min="0"
                        step="0.01"
                        value={row.weight.toString()} // Hiển thị string để nhập dấu chấm
                        onChange={(e) => handleChange(index, 'weight', e.target.value)} // Lưu string
                        className="h-8 text-right"
                      />
                    ) : (
                      <span>{Number(row.weight).toLocaleString('vi-VN')}</span>
                    )}
                  </TableCell>
                  <TableCell className="text-center">
                    {row.image_path ? (
                        <div className="flex justify-center items-center text-blue-600 cursor-pointer" title={row.image_path}>
                            <ImageIcon className="w-4 h-4" />
                        </div>
                    ) : (
                        <span className="text-muted-foreground text-xs">-</span>
                    )}
                  </TableCell>
                  {isEditable && (
                    <TableCell className="text-center">
                      <Button 
                        variant="ghost" 
                        size="icon" 
                        className="h-8 w-8 text-destructive hover:text-destructive/90 hover:bg-destructive/10"
                        onClick={() => handleRemoveRow(index)}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </TableCell>
                  )}
                </TableRow>
              ))
            )}
          </TableBody>
          {/* Footer tổng cộng */}
          {rows.length > 0 && (
             <TableBody className="bg-muted/50 font-medium border-t">
               <TableRow>
                 <TableCell colSpan={3} className="text-right pr-4">Tổng cộng:</TableCell>
                 <TableCell className="text-right">{totalWeight.toLocaleString('vi-VN')} kg</TableCell>
                 <TableCell colSpan={2}></TableCell>
               </TableRow>
             </TableBody>
          )}
        </Table>
      </div>

      {/* Action Buttons */}
      {isEditable && (
        <div className="flex justify-between items-center pt-2">
          <Button variant="outline" onClick={handleAddRow} size="sm" className="border-dashed">
            <Plus className="w-4 h-4 mr-2" /> Thêm dòng
          </Button>

          {isDirty && (
            <div className="flex gap-2 animate-in fade-in slide-in-from-bottom-2">
              <Button variant="ghost" size="sm" onClick={handleCancel}>
                <X className="w-4 h-4 mr-2" /> Hủy
              </Button>
              <Button onClick={handleSave} size="sm" disabled={updateBOM.isPending}>
                <Save className="w-4 h-4 mr-2" /> 
                {updateBOM.isPending ? 'Đang lưu...' : 'Lưu Thay Đổi'}
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};