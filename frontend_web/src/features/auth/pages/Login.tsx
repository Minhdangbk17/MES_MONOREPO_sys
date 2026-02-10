import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Loader2, LogIn } from 'lucide-react';
import { toast } from 'sonner';

// [FIX] Import store trực tiếp (hoặc qua hook nếu project bạn wrap lại)
// Login.tsx
// Trong file src/features/auth/pages/Login.tsx

import { useAuthStore } from "@/stores/useAuthStore";

const Login = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [localError, setLocalError] = useState<string | null>(null);
  
  // [FIX] Lấy action login và state isLoading từ Store
  // Store đã xử lý chuẩn OAuth2 (grant_type, headers) nên sẽ không bị lỗi 422
  const { login, isLoading } = useAuthStore();
  
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);

    if (!username.trim() || !password.trim()) {
      setLocalError("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu");
      return;
    }

    // [FIX] BỎ HOÀN TOÀN ĐOẠN FETCH THỦ CÔNG CŨ
    // Gọi action login của Store
    const result = await login({ username, password });

    if (result.success) {
      toast.success("Đăng nhập thành công! Đang chuyển hướng...");
      // Store đã lưu token và fetchMe, chỉ cần chuyển trang
      navigate('/'); 
    } else {
      console.error("Login Error:", result.message);
      setLocalError(result.message || "Đăng nhập thất bại");
      toast.error(result.message || "Đăng nhập thất bại");
    }
  };

  return (
    <div className="flex items-center justify-center min-h-screen bg-slate-100 p-4">
      <form onSubmit={handleSubmit} className="w-full max-w-md animate-in fade-in zoom-in duration-500">
        <Card className="w-full shadow-xl border-slate-200">
          <CardHeader className="space-y-2 text-center pb-6">
            <div className="mx-auto bg-primary/10 p-3 rounded-full w-fit mb-2">
              <LogIn className="w-8 h-8 text-primary" />
            </div>
            <CardTitle className="text-2xl text-primary font-bold">MES SYSTEM</CardTitle>
            <CardDescription className="text-base">
              Hệ thống điều hành sản xuất thông minh
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4">
            <div className="grid gap-2">
              <Label htmlFor="username">Tên đăng nhập</Label>
              <Input
                id="username"
                type="text"
                placeholder="admin"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoComplete="username"
                className="bg-slate-50 border-slate-200 focus:border-primary focus:ring-primary"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="password">Mật khẩu</Label>
              <Input
                id="password"
                type="password"
                placeholder="••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="current-password"
                className="bg-slate-50 border-slate-200 focus:border-primary focus:ring-primary"
              />
            </div>
            {localError && (
              <div className="p-3 rounded-md bg-destructive/10 text-destructive text-sm font-medium text-center border border-destructive/20">
                {localError}
              </div>
            )}
          </CardContent>
          <CardFooter className="pt-2">
            <Button className="w-full font-bold h-11 text-base shadow-md hover:shadow-lg transition-all" type="submit" disabled={isLoading}>
              {isLoading ? (
                <>
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang xác thực...
                </>
              ) : (
                'Đăng nhập hệ thống'
              )}
            </Button>
          </CardFooter>
        </Card>
        <p className="text-center text-slate-400 text-xs mt-4">
          © 2026 Smart Factory Project. All rights reserved.
        </p>
      </form>
    </div>
  );
};

export default Login;