import React, { useState, useEffect, useMemo } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Shield, Save, RotateCcw, CheckCircle2, Loader2, AlertCircle } from 'lucide-react';
import axiosClient from '../../../core/api/axiosClient';
import { Role, Permission } from '@/types/auth';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';

export default function PermissionMatrix() {
  const queryClient = useQueryClient();
  const [selectedRoleId, setSelectedRoleId] = useState<string | null>(null);
  const [localPermissions, setLocalPermissions] = useState<string[]>([]); // Draft state
  const [isDirty, setIsDirty] = useState(false);

  // 1. Fetch Data
  const { data: roles = [], isLoading: loadingRoles } = useQuery({
    queryKey: ['roles'],
    queryFn: async () => (await axiosClient.get<{ data: Role[] }>('/roles/')).data.data, // Giả định response chuẩn wrapper
  });

  const { data: allPermissions = [], isLoading: loadingPerms } = useQuery({
    queryKey: ['permissions'],
    queryFn: async () => (await axiosClient.get<{ data: Permission[] }>('/permissions/')).data.data,
  });

  // Sync khi chọn Role mới
  useEffect(() => {
    if (selectedRoleId) {
      const role = roles.find(r => r.id === selectedRoleId);
      if (role) {
        setLocalPermissions(role.permissions.map(p => p.id));
        setIsDirty(false);
      }
    } else {
      setLocalPermissions([]);
    }
  }, [selectedRoleId, roles]);

  // 2. Mutation: Save All
  const saveMutation = useMutation({
    mutationFn: async () => {
      if (!selectedRoleId) return;
      await axiosClient.patch(`/roles/${selectedRoleId}/permissions`, {
        permission_ids: localPermissions
      });
    },
    onSuccess: () => {
      toast.success("Cập nhật phân quyền thành công!");
      queryClient.invalidateQueries({ queryKey: ['roles'] });
      setIsDirty(false);
    },
    onError: () => toast.error("Lỗi khi lưu quyền!")
  });

  // 3. Logic Ma trận
  const matrixData = useMemo(() => {
    const grouped: Record<string, Record<string, string>> = {};
    const actionsSet = new Set<string>();

    allPermissions.forEach((perm) => {
      const moduleName = perm.module || perm.name.split(':')[0] || 'other';
      const actionName = perm.name.includes(':') ? perm.name.split(':')[1] : 'access';
      
      actionsSet.add(actionName);
      if (!grouped[moduleName]) grouped[moduleName] = {};
      grouped[moduleName][actionName] = perm.id;
    });

    return { 
      grouped, 
      modules: Object.keys(grouped).sort(), 
      actions: Array.from(actionsSet).sort() 
    };
  }, [allPermissions]);

  // Handler: Toggle Local State
  const handleToggle = (permId: string) => {
    setLocalPermissions(prev => {
      const exists = prev.includes(permId);
      setIsDirty(true);
      return exists ? prev.filter(id => id !== permId) : [...prev, permId];
    });
  };

  const handleToggleRow = (moduleName: string) => {
    const rowPerms = Object.values(matrixData.grouped[moduleName]);
    const allChecked = rowPerms.every(id => localPermissions.includes(id));
    
    setLocalPermissions(prev => {
      setIsDirty(true);
      if (allChecked) return prev.filter(id => !rowPerms.includes(id));
      return [...new Set([...prev, ...rowPerms])];
    });
  };

  if (loadingRoles || loadingPerms) return <div className="p-8 text-center"><Loader2 className="animate-spin inline"/> Đang tải dữ liệu...</div>;

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold">Ma trận Phân quyền</h2>
        {isDirty && (
          <Button onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
            <Save className="mr-2 h-4 w-4" /> 
            {saveMutation.isPending ? 'Đang lưu...' : 'Lưu thay đổi'}
          </Button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card className="md:col-span-1 h-fit">
          <CardHeader>
            <CardTitle className="text-lg">Vai trò</CardTitle>
            <CardDescription>Chọn vai trò để cấp quyền</CardDescription>
          </CardHeader>
          <CardContent>
            <Select onValueChange={setSelectedRoleId} value={selectedRoleId || ''}>
              <SelectTrigger><SelectValue placeholder="-- Chọn vai trò --" /></SelectTrigger>
              <SelectContent>
                {roles.map(role => <SelectItem key={role.id} value={role.id}>{role.name}</SelectItem>)}
              </SelectContent>
            </Select>
            {selectedRoleId && (
              <div className="mt-4 p-3 bg-muted rounded text-sm">
                Đã chọn: <Badge>{localPermissions.length}</Badge> quyền
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="md:col-span-3">
          <CardContent className="p-0 overflow-x-auto">
            {!selectedRoleId ? (
              <div className="p-10 text-center text-muted-foreground flex flex-col items-center">
                <Shield className="h-10 w-10 mb-2 opacity-20"/> Vui lòng chọn vai trò bên trái.
              </div>
            ) : (
              <table className="w-full text-sm text-left">
                <thead className="bg-muted/50 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-3 font-bold">Module</th>
                    {matrixData.actions.map(act => <th key={act} className="px-2 py-3 text-center">{act}</th>)}
                    <th className="px-2 py-3 text-center">All</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {matrixData.modules.map(mod => (
                    <tr key={mod} className="hover:bg-muted/20">
                      <td className="px-4 py-3 font-medium capitalize border-r">{mod}</td>
                      {matrixData.actions.map(act => {
                        const permId = matrixData.grouped[mod][act];
                        return (
                          <td key={act} className="px-2 py-3 text-center">
                            {permId ? (
                              <Checkbox 
                                checked={localPermissions.includes(permId)}
                                onCheckedChange={() => handleToggle(permId)}
                              />
                            ) : <span className="text-muted-foreground">-</span>}
                          </td>
                        );
                      })}
                      <td className="px-2 py-3 text-center border-l">
                         <Button variant="ghost" size="icon" onClick={() => handleToggleRow(mod)} className="h-6 w-6">
                           <CheckCircle2 className="h-4 w-4 text-muted-foreground hover:text-primary"/>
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