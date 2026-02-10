import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Search, Eye, Trash2, Loader2, AlertTriangle } from 'lucide-react';
import { useDebounce } from '@/hooks/useDebounce';
import { toast } from 'sonner';

// Hooks & Types
import { useDesignList, useDesignMutations } from '../hooks/useProductionDesign';
import { DesignStatusLabel, DesignStatusColor, ProductionDesignListItem } from '../types';

// UI Components
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow
} from '@/components/ui/table';
import {
  Pagination, PaginationContent, PaginationItem, PaginationNext, PaginationPrevious
} from '@/components/ui/pagination';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle
} from "@/components/ui/alert-dialog";

export const DesignListPage = () => {
  const navigate = useNavigate();
  
  // State
  const [page, setPage] = useState(1);
  const pageSize = 10;
  const [search, setSearch] = useState('');
  const [itemToDelete, setItemToDelete] = useState<ProductionDesignListItem | null>(null);
  
  const debouncedSearch = useDebounce(search, 500);

  // Fetch Data
  const { data: apiResponse, isLoading, isError } = useDesignList({
    page,
    size: pageSize,
    search: debouncedSearch,
  });

  const { deleteDesign } = useDesignMutations();
  
  // [FIX] Sửa lỗi truy cập items
  // apiResponse bây giờ là { items: [], total: ... }
  const designs = apiResponse?.items || [];
  const totalItems = apiResponse?.total || 0;
  
  // [FIX] Tính toán phân trang
  const totalPages = Math.ceil(totalItems / pageSize);
  const hasNext = page < totalPages;
  const hasPrev = page > 1;

  // Handlers
  const handleCreate = () => navigate('/production-designs/create');
  const handleViewDetail = (id: string) => navigate(`/production-designs/${id}`);

  const confirmDelete = () => {
    if (itemToDelete) {
      deleteDesign.mutate(itemToDelete.id, {
        onSuccess: () => {
          toast.success(`Đã xóa thiết kế ${itemToDelete.design_number}`);
          setItemToDelete(null);
        },
        onError: () => toast.error("Có lỗi xảy ra khi xóa.")
      });
    }
  };

  return (
    <div className="space-y-6 p-6 animate-in fade-in duration-500">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Thiết Kế Sản Xuất</h1>
          <p className="text-muted-foreground">Quản lý định mức kỹ thuật và cấu trúc sản phẩm.</p>
        </div>
        <Button onClick={handleCreate}>
          <Plus className="w-4 h-4 mr-2" /> Tạo Thiết Kế Mới
        </Button>
      </div>

      {/* Filter */}
      <div className="flex items-center gap-2 max-w-sm">
        <div className="relative flex-1">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Tìm theo mã, tên mặt hàng..."
            className="pl-8 bg-background"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
      </div>

      {/* Table */}
      <div className="rounded-md border bg-card">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50">
              <TableHead className="w-[150px]">Mã Thiết Kế</TableHead>
              <TableHead>Tên Mặt Hàng</TableHead>
              <TableHead className="w-[100px] text-center">Phiên bản</TableHead>
              <TableHead className="w-[120px]">Trạng Thái</TableHead>
              <TableHead>Ngày Tạo</TableHead>
              <TableHead className="text-right">Hành Động</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={6} className="h-32 text-center">
                  <div className="flex justify-center items-center gap-2 text-muted-foreground">
                    <Loader2 className="h-5 w-5 animate-spin" /> Đang tải dữ liệu...
                  </div>
                </TableCell>
              </TableRow>
            ) : isError ? (
              <TableRow>
                <TableCell colSpan={6} className="h-32 text-center text-destructive">
                  <div className="flex justify-center items-center gap-2">
                    <AlertTriangle className="h-5 w-5" /> Không thể tải dữ liệu.
                  </div>
                </TableCell>
              </TableRow>
            ) : designs.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="h-32 text-center text-muted-foreground">
                  Không tìm thấy thiết kế nào phù hợp.
                </TableCell>
              </TableRow>
            ) : (
              designs.map((item) => (
                <TableRow key={item.id} className="group">
                  <TableCell className="font-medium font-mono text-blue-600">{item.design_number}</TableCell>
                  <TableCell className="font-medium">{item.item_name}</TableCell>
                  <TableCell className="text-center">
                    <Badge variant="outline" className="bg-slate-50">v{item.version}</Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant={DesignStatusColor[item.status] || 'default'}>
                      {DesignStatusLabel[item.status]}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-muted-foreground text-sm">
                    {new Date(item.created_at).toLocaleDateString('vi-VN')}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                      <Button variant="ghost" size="icon" onClick={() => handleViewDetail(item.id)} title="Xem chi tiết">
                        <Eye className="w-4 h-4 text-primary" />
                      </Button>
                      <Button variant="ghost" size="icon" onClick={() => setItemToDelete(item)} title="Xóa" className="text-destructive hover:text-destructive hover:bg-destructive/10">
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex justify-end">
          <Pagination>
            <PaginationContent>
              <PaginationItem>
                <PaginationPrevious 
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className={!hasPrev ? 'pointer-events-none opacity-50' : 'cursor-pointer'}
                />
              </PaginationItem>
              <PaginationItem className="px-4 text-sm text-muted-foreground flex items-center">
                  Trang {page} / {totalPages}
              </PaginationItem>
              <PaginationItem>
                <PaginationNext 
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className={!hasNext ? 'pointer-events-none opacity-50' : 'cursor-pointer'}
                />
              </PaginationItem>
            </PaginationContent>
          </Pagination>
        </div>
      )}

      {/* Delete Dialog */}
      <AlertDialog open={!!itemToDelete} onOpenChange={(open) => !open && setItemToDelete(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Xác nhận xóa?</AlertDialogTitle>
            <AlertDialogDescription>
              Bạn có chắc chắn muốn xóa thiết kế <strong>{itemToDelete?.design_number}</strong>? 
              <br />Hành động này không thể hoàn tác.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Hủy bỏ</AlertDialogCancel>
            <AlertDialogAction onClick={confirmDelete} className="bg-destructive hover:bg-destructive/90">
              {deleteDesign.isPending ? "Đang xóa..." : "Xóa vĩnh viễn"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};