import React, { useState, useEffect } from 'react';
import { useDesignMutations } from '../../hooks/useProductionDesign';
import { WarpSetup } from '../../types';
import { toast } from 'sonner';
import { Plus, Trash2, Save, X } from 'lucide-react';

import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface WarpSetupTableProps {
  designId: string;
  data: WarpSetup[];
  isEditable: boolean;
}

type UIWarpSetup = WarpSetup & { tempId?: string };

export const WarpSetupTable: React.FC<WarpSetupTableProps> = ({
  designId,
  data,
  isEditable
}) => {
  const { updateBOM } = useDesignMutations();
  const [rows, setRows] = useState<UIWarpSetup[]>([]);
  const [isDirty, setIsDirty] = useState(false);

  useEffect(() => {
    setRows(data.map(item => ({ ...item, tempId: item.id || crypto.randomUUID() })));
    setIsDirty(false);
  }, [data]);

  const handleAddRow = () => {
    const newRow: UIWarpSetup = {
      tempId: crypto.randomUUID(),
      material: '',
      yarn_count: '',
      total_yarns: 0,
      rappo: '',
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

  const handleChange = (index: number, field: keyof WarpSetup, value: any) => {
    const newRows = [...rows];
    // @ts-ignore
    newRows[index][field] = value;
    setRows(newRows);
    setIsDirty(true);
  };

  const handleSave = () => {
    const payload = {
      warp_setups: rows.map(({ tempId, ...rest }) => ({
        ...rest,
        total_yarns: Number(rest.total_yarns) || 0
      }))
    };

    updateBOM.mutate(
      { id: designId, data: payload },
      {
        onSuccess: () => {
          toast.success('Cập nhật mắc sợi thành công');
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

  const totalEnds = rows.reduce((sum, item) => sum + (Number(item.total_yarns) || 0), 0);

  return (
    <div className="space-y-2">
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50">
              <TableHead className="w-[25%]">Nguyên liệu</TableHead>
              <TableHead className="w-[20%]">Chi số</TableHead>
              <TableHead className="w-[20%] text-right">Tổng số sợi</TableHead>
              <TableHead className="w-[25%]">Rappo</TableHead>
              <TableHead className="w-[10%]"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="text-center h-24 text-muted-foreground">
                  Chưa có dữ liệu mắc sợi.
                </TableCell>
              </TableRow>
            ) : (
              rows.map((row, index) => (
                <TableRow key={row.tempId || row.id}>
                  <TableCell>
                    {isEditable ? (
                      <Input
                        value={row.material}
                        onChange={(e) => handleChange(index, 'material', e.target.value)}
                        placeholder="VD: Cotton 100%"
                      />
                    ) : (
                      <span className="font-medium">{row.material}</span>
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
                  <TableCell className="text-right">
                    {isEditable ? (
                      <Input
                        type="number"
                        value={row.total_yarns.toString()}
                        onChange={(e) => handleChange(index, 'total_yarns', e.target.value)}
                        className="text-right"
                      />
                    ) : (
                      <span>{Number(row.total_yarns).toLocaleString('vi-VN')}</span>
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
                <TableCell colSpan={2} className="text-right pr-4">Tổng số sợi:</TableCell>
                <TableCell className="text-right">{totalEnds.toLocaleString('vi-VN')}</TableCell>
                <TableCell colSpan={2}></TableCell>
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
                <Save className="w-4 h-4 mr-2" /> Lưu Thay Đổi
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};