import React, { useState, useMemo } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { 
  Shield, 
  Save, 
  RotateCcw, 
  CheckCircle2, 
  AlertCircle,
  Loader2 
} from 'lucide-react';
import axiosClient from '../../../core/api/axiosClient';
import { Role, Permission } from '../../../types/auth';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner'; // Giả sử dùng thư viện toast này

// Định nghĩa các cột hành động chuẩn cho Ma trận
const MATRIX_ACTIONS = ['view', 'create', 'update', 'delete', 'approve'] as const;
type MatrixAction = typeof MATRIX_ACTIONS[number];

export default function PermissionMatrix() {
  const queryClient = useQueryClient();
  const [selectedRoleId, setSelectedRoleId] = useState<string | null>(null);

  // 1. Fetch dữ liệu: Lấy tất cả Roles và tất cả Permissions khả dụng
  const { data: roles = [], isLoading: isLoadingRoles } = useQuery({
    queryKey: ['roles'],
    queryFn: async () => (await axiosClient.get<Role[]>('/users/roles')).data,
  });

  const { data: allPermissions = [], isLoading: isLoadingPerms } = useQuery({
    queryKey: ['permissions'],
    queryFn: async () => (await axiosClient.get<Permission[]>('/users/permissions')).data,
  });

  // 2. Tìm Role đang được chọn
  const selectedRole = useMemo(() => 
    roles.find(r => r.id === selectedRoleId), 
  [roles, selectedRoleId]);

  // 3. Mutation: Cập nhật quyền cho Role
  const updatePermissionMutation = useMutation({
    mutationFn: async (newPermissionIds: string[]) => {
      if (!selectedRoleId) return;
      // Gửi mảng UUID lên Backend
      await axiosClient.patch(`/users/roles/${selectedRoleId}/permissions`, {
        permission_ids: newPermissionIds
      });
    },
    onSuccess: () => {
      toast.success("Cập nhật phân quyền thành công!");
      queryClient.invalidateQueries({ queryKey: ['roles'] });
    },
    onError: () => {
      toast.error("Lỗi khi cập nhật quyền. Vui lòng thử lại.");
    }
  });

  // 4. Logic biến đổi dữ liệu phẳng thành Ma trận (Matrix Transformation)
  // Output: { 'users': { view: 'uuid1', create: 'uuid2' }, 'production': ... }
  const matrixData = useMemo(() => {
    const grouped: Record<string, Record<string, string>> = {};

    allPermissions.forEach((perm) => {
      // Giả sử naming convention của Backend là "module:action" (vd: users:view)
      // Nếu backend có field 'module' riêng thì dùng perm.module
      const moduleName = perm.module || perm.name.split(':')[0]; 
      const actionName = perm.name.split(':')[1];

      if (!grouped[moduleName]) {
        grouped[moduleName] = {};
      }
      grouped[moduleName][actionName] = perm.id;
    });

    return grouped;
  }, [allPermissions]);

  // Danh sách các module (Dòng của bảng)
  const modules = Object.keys(matrixData);

  // 5. Handler: Toggle 1 quyền cụ thể
  const handleToggle = (permId: string) => {
    if (!selectedRole) return;
    
    const currentPermIds = selectedRole.permissions.map(p => p.id);
    const isHas = currentPermIds.includes(permId);
    
    let newPermIds;
    if (isHas) {
      newPermIds = currentPermIds.filter(id => id !== permId); // Remove
    } else {
      newPermIds = [...currentPermIds, permId]; // Add
    }

    // Gọi API update ngay lập tức (hoặc có thể gom lại nút Save cuối cùng tùy UX)
    updatePermissionMutation.mutate(newPermIds);
  };

  // 6. Handler: Toggle toàn bộ dòng (Check All Row)
  const handleToggleRow = (moduleName: string) => {
    if (!selectedRole) return;

    const rowPerms = matrixData[moduleName]; // { view: id1, edit: id2 ... }
    const rowPermIds = Object.values(rowPerms);
    const currentPermIds = selectedRole.permissions.map(p => p.id);

    // Kiểm tra xem đã check hết chưa
    const isAllChecked = rowPermIds.every(id => currentPermIds.includes(id));

    let newPermIds;
    if (isAllChecked) {
      // Uncheck all
      newPermIds = currentPermIds.filter(id => !rowPermIds.includes(id));
    } else {
      // Check all (Merge unique)
      newPermIds = [...new Set([...currentPermIds, ...rowPermIds])];
    }

    updatePermissionMutation.mutate(newPermIds);
  };

  if (isLoadingRoles || isLoadingPerms) {
    return <div className="p-8 flex justify-center"><Loader2 className="animate-spin h-8 w-8 text-blue-600"/></div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-end">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Ma trận Phân quyền (RBAC)</h2>
          <p className="text-muted-foreground">Cấp quyền truy cập chi tiết cho từng vai trò trong hệ thống.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Cột trái: Chọn Role */}
        <Card className="md:col-span-1 h-fit">
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <Shield className="h-5 w-5 text-blue-600" /> Vai trò
            </CardTitle>
            <CardDescription>Chọn vai trò cần cấu hình</CardDescription>
          </CardHeader>
          <CardContent>
            <Select onValueChange={setSelectedRoleId} value={selectedRoleId || ''}>
              <SelectTrigger>
                <SelectValue placeholder="-- Chọn vai trò --" />
              </SelectTrigger>
              <SelectContent>
                {roles.map(role => (
                  <SelectItem key={role.id} value={role.id} className="cursor-pointer">
                    <span className="font-medium">{role.name.toUpperCase()}</span>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {selectedRole && (
              <div className="mt-6 space-y-4">
                <div className="p-3 bg-slate-50 rounded-md border text-sm">
                  <p className="font-semibold text-slate-700">Thống kê:</p>
                  <div className="flex justify-between mt-2">
                    <span>Quyền đã cấp:</span>
                    <Badge variant="secondary">{selectedRole.permissions.length}</Badge>
                  </div>
                </div>
                <Button 
                  variant="outline" 
                  className="w-full"
                  onClick={() => queryClient.invalidateQueries({ queryKey: ['roles'] })}
                >
                  <RotateCcw className="mr-2 h-4 w-4" /> Làm mới dữ liệu
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Cột phải: Ma trận Checkbox */}
        <Card className="md:col-span-3">
          <CardHeader className="pb-3 border-b">
            <div className="flex items-center justify-between">
              <CardTitle>Bảng phân quyền chi tiết</CardTitle>
              {updatePermissionMutation.isPending && (
                <span className="text-sm text-blue-600 flex items-center animate-pulse">
                  <Save className="h-4 w-4 mr-1" /> Đang lưu thay đổi...
                </span>
              )}
            </div>
          </CardHeader>
          <CardContent className="p-0 overflow-x-auto">
            {!selectedRoleId ? (
              <div className="flex flex-col items-center justify-center py-16 text-slate-400">
                <Shield className="h-16 w-16 mb-4 opacity-20" />
                <p>Vui lòng chọn một Vai trò bên trái để hiển thị bảng quyền.</p>
              </div>
            ) : (
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 uppercase bg-slate-50 border-b">
                  <tr>
                    <th className="px-6 py-3 font-bold w-[200px]">Module Chức năng</th>
                    {MATRIX_ACTIONS.map(action => (
                      <th key={action} className="px-6 py-3 text-center">{action}</th>
                    ))}
                    <th className="px-6 py-3 text-center w-[100px]">Tất cả</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {modules.map(moduleName => (
                    <tr key={moduleName} className="hover:bg-slate-50 transition-colors">
                      {/* Tên Module */}
                      <td className="px-6 py-4 font-medium text-slate-900 border-r capitalize">
                        {moduleName}
                      </td>

                      {/* Các cột hành động (View, Create...) */}
                      {MATRIX_ACTIONS.map(action => {
                        const permId = matrixData[moduleName]?.[action];
                        const isChecked = permId 
                          ? selectedRole.permissions.some(p => p.id === permId) 
                          : false;

                        return (
                          <td key={action} className="px-6 py-4 text-center">
                            {permId ? (
                              <Checkbox 
                                checked={isChecked}
                                onCheckedChange={() => handleToggle(permId)}
                                className="data-[state=checked]:bg-blue-600 data-[state=checked]:border-blue-600"
                              />
                            ) : (
                              <span className="text-slate-200">-</span>
                            )}
                          </td>
                        );
                      })}

                      {/* Cột thao tác nhanh: Check All */}
                      <td className="px-6 py-4 text-center border-l bg-slate-50/50">
                        <Button 
                          variant="ghost" 
                          size="sm" 
                          className="h-8 w-8 p-0"
                          onClick={() => handleToggleRow(moduleName)}
                        >
                          <CheckCircle2 className="h-4 w-4 text-slate-400 hover:text-blue-600" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}