import React, { useState, useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { Plus, Trash2, Save, X, RotateCcw } from 'lucide-react';

import { WeftYarn } from '../../types';
import { useDesignMutations } from '../../hooks/useProductionDesign'; // Hook mới

import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface WeftYarnTableProps {
  designId: string;
  data: WeftYarn[];
  isEditable: boolean;
}

// Mở rộng type để hỗ trợ tempId cho UI (tránh lỗi key trùng)
type UIWeftYarn = WeftYarn & { tempId?: string };

export const WeftYarnTable: React.FC<WeftYarnTableProps> = ({
  designId,
  data,
  isEditable
}) => {
  const { updateBOM } = useDesignMutations();
  const [rows, setRows] = useState<UIWeftYarn[]>([]);
  const [isDirty, setIsDirty] = useState(false);

  // Sync dữ liệu từ props khi mới load hoặc user hủy bỏ
  useEffect(() => {
    setRows(data.map(item => ({ ...item, tempId: item.id || crypto.randomUUID() })));
    setIsDirty(false);
  }, [data]);

  // --- ACTIONS ---

  const handleAddRow = () => {
    const newRow: UIWeftYarn = {
      tempId: crypto.randomUUID(), // Key duy nhất cho React
      yarn_type: '',
      yarn_count: '',
      rappo: '',
      weight: 0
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

  const handleChange = (index: number, field: keyof WeftYarn, value: any) => {
    const newRows = [...rows];
    // @ts-ignore
    newRows[index][field] = value;
    setRows(newRows);
    setIsDirty(true);
  };

  const handleSave = () => {
    // Convert dữ liệu trước khi gửi đi (ép kiểu số)
    const payload = {
      weft_yarns: rows.map(({ tempId, ...rest }) => ({
        ...rest,
        weight: Number(rest.weight) || 0 // Đảm bảo là số khi lưu
      }))
    };

    updateBOM.mutate(
      { id: designId, data: payload },
      {
        onSuccess: () => {
          toast.success('Cập nhật sợi ngang thành công');
          setIsDirty(false);
        },
        onError: () => toast.error('Lỗi khi lưu dữ liệu')
      }
    );
  };

  const handleCancel = () => {
    setRows(data.map(item => ({ ...item, tempId: item.id || crypto.randomUUID() })));
    setIsDirty(false);
  };

  const totalWeight = rows.reduce((sum, item) => sum + (Number(item.weight) || 0), 0);

  return (
    <div className="space-y-2">
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50">
              <TableHead className="w-[30%]">Loại sợi</TableHead>
              <TableHead className="w-[20%]">Chi số</TableHead>
              <TableHead className="w-[20%]">Rappo</TableHead>
              <TableHead className="w-[20%] text-right">Trọng lượng (kg)</TableHead>
              <TableHead className="w-[10%]"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="text-center h-24 text-muted-foreground">
                  Chưa có dữ liệu sợi ngang.
                </TableCell>
              </TableRow>
            ) : (
              rows.map((row, index) => (
                <TableRow key={row.tempId || row.id}> 
                  <TableCell>
                    {isEditable ? (
                      <Input
                        value={row.yarn_type}
                        onChange={(e) => handleChange(index, 'yarn_type', e.target.value)}
                        placeholder="Tên loại sợi..."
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
                      />
                    ) : (
                      <span>{row.yarn_count}</span>
                    )}
                  </TableCell>
                  <TableCell>
                    {isEditable ? (
                      <Input
                        value={row.rappo || ''}
                        onChange={(e) => handleChange(index, 'rappo', e.target.value)}
                      />
                    ) : (
                      <span>{row.rappo || '-'}</span>
                    )}
                  </TableCell>
                  <TableCell className="text-right">
                    {isEditable ? (
                      <Input
                        type="number"
                        value={row.weight.toString()} // Hiển thị dưới dạng chuỗi để nhập được dấu chấm
                        onChange={(e) => handleChange(index, 'weight', e.target.value)} // Lưu string tạm thời
                        className="text-right"
                      />
                    ) : (
                      <span>{Number(row.weight).toLocaleString('vi-VN')}</span>
                    )}
                  </TableCell>
                  <TableCell>
                    {isEditable && (
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleRemoveRow(index)}
                        className="h-8 w-8 text-destructive hover:bg-destructive/10"
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    )}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
          {rows.length > 0 && (
            <TableBody className="bg-muted/50 font-medium border-t">
              <TableRow>
                <TableCell colSpan={3} className="text-right pr-4">Tổng cộng:</TableCell>
                <TableCell className="text-right">{totalWeight.toLocaleString('vi-VN')} kg</TableCell>
                <TableCell></TableCell>
              </TableRow>
            </TableBody>
          )}
        </Table>
      </div>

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