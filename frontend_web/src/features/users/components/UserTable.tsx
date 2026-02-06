// src/modules/users/components/UserTable.tsx
import React, { useState, useMemo } from 'react';
import {
  useReactTable,
  getCoreRowModel,
  flexRender,
  ColumnDef,
  SortingState,
  PaginationState,
} from '@tanstack/react-table';
import { 
  Edit, 
  Trash2, 
  MoreHorizontal, 
  Plus, 
  Search, 
  ArrowUpDown 
} from 'lucide-react';
import { useUsers } from "../hooks/useUsers";
import { User } from '../../types/auth';
import { useUserMutations } from '../hooks/useUserMutations';

// --- Giả lập import các components UI ---
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { useDebounce } from '@/core/hooks/useDebounce'; 

// --- IMPORT COMPONENT MODAL ---
import { UserDialog } from './UserDialog';

const UserTable = () => {
  // 1. State Management
  const [sorting, setSorting] = useState<SortingState>([]);
  const [pagination, setPagination] = useState<PaginationState>({
    pageIndex: 0,
    pageSize: 10,
  });
  const [globalFilter, setGlobalFilter] = useState('');
  const [isCreateOpen, setCreateOpen] = useState(false);

  // Hook Mutations (Bạn cần bổ sung hàm deleteUser vào file useUserMutations.ts nếu chưa có)
  const { createUser } = useUserMutations(); 
  
  // Debounce search input (500ms)
  const debouncedSearch = useDebounce(globalFilter, 500);

  // 2. Fetch Data (Server-side)
  // Hook useUsers đã được cập nhật để nhận params sort và trả về { items, total }
  const { data, isLoading, isError, refetch } = useUsers(
    pagination.pageIndex,
    pagination.pageSize,
    debouncedSearch,
    sorting
  );

  // --- LOGIC PHÂN TRANG MỚI (QUAN TRỌNG) ---
  // Sử dụng field 'total' từ API response mới để tính tổng số trang
  const defaultData = useMemo(() => [], []);
  const tableData = data?.items ?? defaultData;
  const totalRows = data?.total ?? 0;
  const pageCount = Math.ceil(totalRows / pagination.pageSize);

  // Hàm xử lý xóa nhanh (Demo logic)
  const handleDelete = (user: User) => {
    if (window.confirm(`Bạn có chắc chắn muốn xóa user ${user.username}?`)) {
        // Gọi mutation xóa ở đây (ví dụ: deleteUser.mutate(user.id))
        console.log("Delete user:", user.id);
        // Sau khi xóa xong nhớ gọi refetch() hoặc invalidateQueries
    }
  };

  // 3. Định nghĩa Cột
  const columns = useMemo<ColumnDef<User>[]>(
    () => [
      {
        accessorKey: 'username',
        header: ({ column }) => {
          return (
            <Button
              variant="ghost"
              onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
              className="px-0 hover:bg-transparent"
            >
              Tên đăng nhập
              <ArrowUpDown className="ml-2 h-4 w-4" />
            </Button>
          )
        },
        cell: ({ row }) => <div className="font-medium text-blue-600">{row.getValue('username')}</div>,
      },
      {
        accessorKey: 'full_name',
        header: 'Họ và tên',
        cell: ({ row }) => (
          <div className="flex flex-col">
            <span className="font-medium">{row.original.full_name}</span>
            <span className="text-xs text-gray-500">{row.original.email}</span>
          </div>
        ),
      },
      {
        accessorKey: 'roles',
        header: 'Vai trò',
        cell: ({ row }) => {
          const roles = row.original.roles;
          return (
            <div className="flex flex-wrap gap-1">
              {roles && roles.length > 0 ? (
                roles.map((role) => (
                  <Badge 
                    key={role.id} 
                    variant={role.name === 'Admin' ? 'destructive' : 'secondary'}
                    className="text-[10px] uppercase"
                  >
                    {role.name}
                  </Badge>
                ))
              ) : (
                <span className="text-xs text-gray-400 italic">Chưa phân quyền</span>
              )}
            </div>
          );
        },
      },
      {
        accessorKey: 'is_active',
        header: 'Trạng thái',
        cell: ({ row }) => {
          const isActive = row.getValue('is_active');
          return (
            <Badge variant={isActive ? 'default' : 'outline'} className={isActive ? 'bg-green-100 text-green-800 hover:bg-green-200' : 'text-gray-500'}>
              {isActive ? 'Hoạt động' : 'Đã khóa'}
            </Badge>
          );
        },
      },
      {
        id: 'actions',
        cell: ({ row }) => {
          const user = row.original;
          return (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="h-8 w-8 p-0">
                  <span className="sr-only">Mở menu</span>
                  <MoreHorizontal className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>Thao tác</DropdownMenuLabel>
                <DropdownMenuItem onClick={() => navigator.clipboard.writeText(user.id)}>
                  Sao chép ID
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => console.log('Edit', user)}>
                  <Edit className="mr-2 h-4 w-4" /> Sửa thông tin
                </DropdownMenuItem>
                <DropdownMenuItem 
                  className="text-red-600 focus:text-red-600 cursor-pointer"
                  onClick={() => handleDelete(user)}
                >
                  <Trash2 className="mr-2 h-4 w-4" /> Xóa tài khoản
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          );
        },
      },
    ],
    []
  );

  // 4. Khởi tạo Table Instance
  const table = useReactTable({
    data: tableData, // Dữ liệu items đã tách
    columns,
    pageCount: pageCount, // Tổng số trang tính từ total của API
    state: {
      sorting,
      pagination,
    },
    manualPagination: true,
    manualSorting: true,
    onSortingChange: setSorting,
    onPaginationChange: setPagination,
    getCoreRowModel: getCoreRowModel(),
  });

  // 5. Render UI
  return (
    <div className="w-full space-y-4 bg-white p-6 rounded-lg shadow-sm border border-slate-100">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-slate-900">Quản lý nhân sự</h2>
          <p className="text-sm text-slate-500">Danh sách tài khoản và phân quyền hệ thống MES.</p>
        </div>
        
        <Button 
          className="bg-blue-600 hover:bg-blue-700"
          onClick={() => setCreateOpen(true)}
        >
          <Plus className="mr-2 h-4 w-4" /> Thêm mới
        </Button>
      </div>

      {/* Toolbar */}
      <div className="flex items-center py-2">
        <div className="relative max-w-sm w-full">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-slate-400" />
          <Input
            placeholder="Tìm kiếm theo tên hoặc email..."
            value={globalFilter}
            onChange={(event) => setGlobalFilter(event.target.value)}
            className="pl-8"
          />
        </div>
      </div>

      {/* Table */}
      <div className="rounded-md border">
        <Table>
          <TableHeader className="bg-slate-50 sticky top-0 z-10">
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => {
                  return (
                    <TableHead key={header.id} className="font-bold text-slate-700">
                      {header.isPlaceholder
                        ? null
                        : flexRender(
                            header.column.columnDef.header,
                            header.getContext()
                          )}
                    </TableHead>
                  );
                })}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {isLoading ? (
              // Loading Skeleton
              Array.from({ length: 5 }).map((_, index) => (
                <TableRow key={index}>
                  {columns.map((col, i) => (
                    <TableCell key={i}><Skeleton className="h-6 w-full" /></TableCell>
                  ))}
                </TableRow>
              ))
            ) : table.getRowModel().rows?.length ? (
              // Data Rows
              table.getRowModel().rows.map((row) => (
                <TableRow
                  key={row.id}
                  data-state={row.getIsSelected() && "selected"}
                  className="hover:bg-slate-50 transition-colors"
                >
                  {row.getVisibleCells().map((cell) => (
                    <TableCell key={cell.id} className="py-3">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : (
              // Empty State
              <TableRow>
                <TableCell colSpan={columns.length} className="h-24 text-center text-slate-500">
                  {isError ? "Có lỗi xảy ra khi tải dữ liệu." : "Không tìm thấy kết quả nào."}
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination Controls */}
      <div className="flex items-center justify-end space-x-2 py-2">
        <div className="flex-1 text-sm text-muted-foreground">
          Trang {table.getState().pagination.pageIndex + 1} / {table.getPageCount() || 1} 
          <span className="ml-2 text-xs text-slate-400">
            ({totalRows} bản ghi)
          </span>
        </div>
        <div className="space-x-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
          >
            Trước
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
          >
            Sau
          </Button>
        </div>
      </div>

      {/* Modal Dialog */}
      <UserDialog 
        open={isCreateOpen} 
        onClose={() => setCreateOpen(false)} 
      />
    </div>
  );
};

export default UserTable;