import React, { useState, useEffect } from 'react';
import { useUserMutations } from '../hooks/useUserMutations';
import { useRoles } from '../hooks/useUsers'; // Import hook roles
import { Button } from '@/components/ui/button';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea } from '@/components/ui/scroll-area';

interface UserDialogProps {
  open: boolean;
  onClose: () => void;
}

export const UserDialog = ({ open, onClose }: UserDialogProps) => {
  const { createUser } = useUserMutations();
  
  // Sử dụng Hook lấy Roles
  const { data: apiResponse, isLoading: isLoadingRoles } = useRoles();
  const roles = apiResponse?.data || [];
  
  const [formData, setFormData] = useState({
    username: '',
    full_name: '',
    email: '',
    password: '',
    role_ids: [] as string[]
  });

  useEffect(() => {
    if (open) {
      setFormData({ 
        username: '', full_name: '', email: '', password: '', role_ids: [] 
      });
    }
  }, [open]);

  const handleRoleChange = (roleId: string, checked: boolean) => {
    setFormData(prev => ({
      ...prev,
      role_ids: checked 
        ? [...prev.role_ids, roleId] 
        : prev.role_ids.filter(id => id !== roleId)
    }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createUser.mutate(formData, {
      onSuccess: () => onClose()
    });
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Thêm nhân sự mới</DialogTitle>
          <DialogDescription>Tạo tài khoản và phân quyền truy cập.</DialogDescription>
        </DialogHeader>
        
        <form onSubmit={handleSubmit} className="grid gap-4 py-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Username <span className="text-red-500">*</span></Label>
              <Input
                required
                value={formData.username}
                onChange={(e) => setFormData({...formData, username: e.target.value})}
                placeholder="VD: user123"
              />
            </div>
            <div className="space-y-2">
              <Label>Họ và tên</Label>
              <Input
                value={formData.full_name}
                onChange={(e) => setFormData({...formData, full_name: e.target.value})}
                placeholder="VD: Nguyễn Văn A"
              />
            </div>
          </div>
          
          <div className="space-y-2">
            <Label>Email <span className="text-red-500">*</span></Label>
            <Input
              type="email" required
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
              placeholder="email@example.com"
            />
          </div>

          <div className="space-y-2">
            <Label>Mật khẩu <span className="text-red-500">*</span></Label>
            <Input
              type="password" required minLength={6}
              value={formData.password}
              onChange={(e) => setFormData({...formData, password: e.target.value})}
            />
          </div>

          <div className="space-y-2">
            <Label>Vai trò (Roles)</Label>
            <div className="border rounded-md p-3 bg-slate-50">
              {isLoadingRoles ? (
                <Skeleton className="h-20 w-full" />
              ) : roles.length > 0 ? (
                <ScrollArea className="h-[120px]">
                  <div className="grid grid-cols-2 gap-3">
                    {roles.map((role) => (
                      <div key={role.id} className="flex items-start space-x-2">
                        <Checkbox 
                          id={`role-${role.id}`} 
                          checked={formData.role_ids.includes(role.id)}
                          onCheckedChange={(c) => handleRoleChange(role.id, c as boolean)}
                        />
                        <div className="grid gap-1.5">
                          <label htmlFor={`role-${role.id}`} className="text-sm font-medium cursor-pointer">
                            {role.name}
                          </label>
                        </div>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              ) : (
                <p className="text-sm text-muted-foreground text-center">Chưa có vai trò nào.</p>
              )}
            </div>
          </div>
          
          <DialogFooter>
            <Button type="button" variant="ghost" onClick={onClose}>Hủy</Button>
            <Button type="submit" disabled={createUser.isPending}>
              {createUser.isPending ? 'Đang tạo...' : 'Xác nhận'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};