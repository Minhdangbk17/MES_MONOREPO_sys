// src/modules/users/components/UserDialog.tsx
import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useUserMutations } from '../hooks/useUserMutations';
import axiosClient from '../../../core/api/axiosClient';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox'; // Giả định bạn có component này từ Shadcn
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea } from '@/components/ui/scroll-area';

// Định nghĩa nhanh Interface cho Role (khớp với API /roles/)
interface RoleOption {
  id: string;
  name: string;
  label: string;
  description?: string;
}

interface UserDialogProps {
  open: boolean;
  onClose: () => void;
}

export const UserDialog = ({ open, onClose }: UserDialogProps) => {
  const { createUser } = useUserMutations();

  // 1. Fetch danh sách Roles từ API để hiển thị lựa chọn
  const { data: roles, isLoading: isLoadingRoles } = useQuery({
    queryKey: ['roles', 'list'], // Key cache riêng cho dropdown
    queryFn: async () => {
      const { data } = await axiosClient.get<RoleOption[]>('/roles/');
      return data;
    },
    enabled: open, // Chỉ fetch khi mở modal để tiết kiệm resource
    staleTime: 5 * 60 * 1000, // Cache 5 phút
  });
  
  // State quản lý form
  const [formData, setFormData] = useState({
    username: '',
    full_name: '',
    email: '',
    password: '',
    role_ids: [] as string[] // Mảng chứa các Role ID đã chọn
  });

  // Reset form khi đóng/mở modal
  useEffect(() => {
    if (open) {
      setFormData({ 
        username: '', 
        full_name: '', 
        email: '', 
        password: '', 
        role_ids: [] 
      });
    }
  }, [open]);

  // Logic xử lý Checkbox Role
  const handleRoleChange = (roleId: string, checked: boolean) => {
    setFormData(prev => {
      if (checked) {
        // Nếu check -> Thêm vào mảng
        return { ...prev, role_ids: [...prev.role_ids, roleId] };
      } else {
        // Nếu uncheck -> Lọc bỏ khỏi mảng
        return { ...prev, role_ids: prev.role_ids.filter(id => id !== roleId) };
      }
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate cơ bản
    if (formData.role_ids.length === 0) {
      // Có thể hiển thị toast cảnh báo nếu bắt buộc phải chọn Role
      // return;
    }

    // Gọi API Tạo mới
    createUser.mutate(formData, {
      onSuccess: () => {
        onClose(); // Đóng modal nếu thành công
      }
    });
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Thêm nhân sự mới</DialogTitle>
          <DialogDescription>
            Tạo tài khoản và phân quyền truy cập hệ thống.
          </DialogDescription>
        </DialogHeader>
        
        <form onSubmit={handleSubmit} className="grid gap-4 py-4">
          {/* Hàng 1: Username & Fullname */}
          <div className="grid grid-cols-2 gap-4">
            <div className="grid gap-2">
              <Label htmlFor="username">Username <span className="text-red-500">*</span></Label>
              <Input
                id="username"
                placeholder="VD: nguyenva"
                value={formData.username}
                onChange={(e) => setFormData({...formData, username: e.target.value})}
                required
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="fullname">Họ và tên</Label>
              <Input
                id="fullname"
                placeholder="VD: Nguyễn Văn A"
                value={formData.full_name}
                onChange={(e) => setFormData({...formData, full_name: e.target.value})}
              />
            </div>
          </div>
          
          {/* Hàng 2: Email */}
          <div className="grid gap-2">
            <Label htmlFor="email">Email <span className="text-red-500">*</span></Label>
            <Input
              id="email"
              type="email"
              placeholder="user@example.com"
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
              required
            />
          </div>

          {/* Hàng 3: Password */}
          <div className="grid gap-2">
            <Label htmlFor="password">Mật khẩu <span className="text-red-500">*</span></Label>
            <Input
              id="password"
              type="password"
              placeholder="Tối thiểu 6 ký tự"
              value={formData.password}
              onChange={(e) => setFormData({...formData, password: e.target.value})}
              required
              minLength={6}
            />
          </div>

          {/* Hàng 4: Phân quyền (Roles) */}
          <div className="grid gap-2">
            <Label>Phân quyền vai trò</Label>
            <div className="border rounded-md p-3 bg-slate-50">
              {isLoadingRoles ? (
                <div className="space-y-2">
                  <Skeleton className="h-4 w-full" />
                  <Skeleton className="h-4 w-3/4" />
                </div>
              ) : roles && roles.length > 0 ? (
                <ScrollArea className="h-[120px]">
                  <div className="grid grid-cols-2 gap-3">
                    {roles.map((role) => (
                      <div key={role.id} className="flex items-start space-x-2">
                        <Checkbox 
                          id={`role-${role.id}`} 
                          checked={formData.role_ids.includes(role.id)}
                          onCheckedChange={(checked) => handleRoleChange(role.id, checked as boolean)}
                        />
                        <div className="grid gap-1.5 leading-none">
                          <label
                            htmlFor={`role-${role.id}`}
                            className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                          >
                            {role.label || role.name}
                          </label>
                          {role.description && (
                            <p className="text-[10px] text-muted-foreground">
                              {role.description}
                            </p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              ) : (
                <p className="text-sm text-muted-foreground text-center py-2">Chưa có vai trò nào được cấu hình.</p>
              )}
            </div>
          </div>
          
          <DialogFooter className="mt-4">
            <Button type="button" variant="outline" onClick={onClose}>Hủy bỏ</Button>
            <Button type="submit" disabled={createUser.isPending}>
              {createUser.isPending ? 'Đang khởi tạo...' : 'Tạo nhân sự'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};