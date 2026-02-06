import React, { useState } from 'react';
import { format } from 'date-fns';
import { 
  Eye, 
  History, 
  AlertCircle
} from 'lucide-react';
import { useAuditLogs, AuditLog } from '../hooks/useAuditLogs';
import { LogDiffViewer } from '../components/LogDiffViewer';

// UI Components
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow
} from '@/components/ui/table';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

export default function AuditLogViewer() {
  // --- STATE ---
  const [pagination, setPagination] = useState({ pageIndex: 0, pageSize: 20 });
  const [filterAction, setFilterAction] = useState('ALL');
  const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);

  // --- DATA FETCHING ---
  // Hook này trả về data theo cấu trúc: { items: AuditLog[], total: number, has_next: boolean }
  const { data, isLoading } = useAuditLogs(
    pagination.pageIndex, 
    pagination.pageSize, 
    { action: filterAction }
  );

  // An toàn: Đảm bảo logList luôn là một mảng, tránh lỗi "Cannot read properties of undefined (reading 'map')"
  const logList = data?.items || [];
  const totalRecords = data?.total || 0;
  const hasNextPage = data?.has_next || false;

  // --- HELPER FUNCTIONS ---
  const getActionColor = (action: string) => {
    switch (action) {
      case 'INSERT':
      case 'CREATE': return 'bg-green-100 text-green-800 border-green-200';
      case 'UPDATE': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'DELETE': return 'bg-red-100 text-red-800 border-red-200';
      case 'LOGIN': return 'bg-purple-100 text-purple-800 border-purple-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  return (
    <div className="space-y-4 bg-white p-6 rounded-lg shadow-sm border border-slate-100 h-full flex flex-col">
      {/* --- HEADER & FILTER --- */}
      <div className="flex justify-between items-center pb-4 border-b">
        <div className="flex items-center gap-2">
          <History className="h-5 w-5 text-blue-600" />
          <h2 className="text-lg font-bold text-slate-800">Nhật ký truy vết hệ thống</h2>
        </div>
        
        <div className="flex gap-2">
           <Select value={filterAction} onValueChange={(val) => {
             setFilterAction(val);
             setPagination(p => ({ ...p, pageIndex: 0 })); // Reset về trang 1 khi filter
           }}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Lọc theo hành động" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="ALL">Tất cả hành động</SelectItem>
              <SelectItem value="INSERT">Tạo mới (Insert)</SelectItem>
              <SelectItem value="UPDATE">Cập nhật (Update)</SelectItem>
              <SelectItem value="DELETE">Xóa (Delete)</SelectItem>
              <SelectItem value="LOGIN">Đăng nhập</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* --- TABLE CONTENT --- */}
      <div className="flex-1 overflow-auto rounded-md border relative min-h-[400px]">
        <Table>
          <TableHeader className="sticky top-0 bg-slate-50 z-10 shadow-sm">
            <TableRow>
              <TableHead className="w-[180px]">Thời gian</TableHead>
              <TableHead className="w-[200px]">Người thực hiện</TableHead>
              <TableHead className="w-[120px]">Hành động</TableHead>
              <TableHead>Đối tượng</TableHead>
              <TableHead className="text-right">Chi tiết</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              // Loading State
              <TableRow>
                <TableCell colSpan={5} className="h-24 text-center">
                  <div className="flex flex-col items-center justify-center gap-2 text-slate-500">
                     <span className="loading loading-spinner loading-md"></span>
                     <span>Đang tải dữ liệu...</span>
                  </div>
                </TableCell>
              </TableRow>
            ) : logList.length === 0 ? (
              // Empty State
              <TableRow>
                <TableCell colSpan={5} className="h-64 text-center">
                  <div className="flex flex-col items-center justify-center gap-2 text-slate-400">
                    <AlertCircle className="h-8 w-8" />
                    <span>Không tìm thấy bản ghi nào.</span>
                  </div>
                </TableCell>
              </TableRow>
            ) : (
              // Data Mapping (Safe)
              logList.map((log) => (
                <TableRow key={log.id} className="hover:bg-slate-50 transition-colors">
                  <TableCell className="font-mono text-xs text-slate-600">
                    {format(new Date(log.created_at), 'dd/MM/yyyy HH:mm:ss')}
                  </TableCell>
                  <TableCell>
                    <div className="font-medium text-sm text-slate-800">{log.actor_name || 'Hệ thống'}</div>
                    <div className="text-xs text-slate-400 flex items-center gap-1">
                      IP: {log.ip_address || 'N/A'}
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline" className={`${getActionColor(log.action)} font-semibold`}>
                      {log.action}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-sm">
                    <div className="flex flex-col">
                      <span className="font-semibold text-slate-700 uppercase text-xs tracking-wider">
                        {log.target_resource || 'N/A'}
                      </span>
                      {log.target_id && (
                        <span className="font-mono text-[10px] text-slate-400">
                          ID: {log.target_id.slice(0, 8)}...
                        </span>
                      )}
                    </div>
                  </TableCell>
                  <TableCell className="text-right">
                    <Button 
                      variant="ghost" 
                      size="sm" 
                      className="hover:text-blue-600 hover:bg-blue-50"
                      onClick={() => setSelectedLog(log)}
                    >
                      <Eye className="h-4 w-4 mr-1" />
                      Xem
                    </Button>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* --- PAGINATION --- */}
      <div className="flex justify-between items-center pt-2 text-sm text-slate-500 border-t mt-2">
        <span>Tổng số: <span className="font-medium text-slate-700">{totalRecords}</span> bản ghi</span>
        <div className="space-x-2">
          <Button 
            variant="outline" size="sm" 
            disabled={pagination.pageIndex === 0 || isLoading}
            onClick={() => setPagination(p => ({ ...p, pageIndex: p.pageIndex - 1 }))}
          >Trước</Button>
          <span className="mx-2">Trang {pagination.pageIndex + 1}</span>
          <Button 
            variant="outline" size="sm" 
            disabled={!hasNextPage || isLoading}
            onClick={() => setPagination(p => ({ ...p, pageIndex: p.pageIndex + 1 }))}
          >Sau</Button>
        </div>
      </div>

      {/* --- MODAL DETAILS DIFF --- */}
      <Dialog open={!!selectedLog} onOpenChange={(open) => !open && setSelectedLog(null)}>
        <DialogContent className="max-w-4xl max-h-[85vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <History className="h-5 w-5" />
              Chi tiết thay đổi dữ liệu
            </DialogTitle>
          </DialogHeader>
          
          {selectedLog && (
            <div className="mt-4">
              <div className="grid grid-cols-2 gap-4 mb-6 bg-slate-50 p-3 rounded border">
                 <div>
                    <span className="text-xs text-slate-500 uppercase font-bold">Thời gian</span>
                    <div className="text-sm">{format(new Date(selectedLog.created_at), 'dd/MM/yyyy HH:mm:ss')}</div>
                 </div>
                 <div>
                    <span className="text-xs text-slate-500 uppercase font-bold">Người thực hiện</span>
                    <div className="text-sm">{selectedLog.actor_name} ({selectedLog.ip_address})</div>
                 </div>
              </div>

              <LogDiffViewer 
                action={selectedLog.action}
                oldValues={selectedLog.old_values}
                newValues={selectedLog.new_values}
              />
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}