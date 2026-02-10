// src/context/AuthProvider.tsx
import React, { createContext, useContext, useState, useEffect } from 'react';
import axiosClient from '@/core/api/axiosClient';
import { User, LoginResponse } from '@/types/auth';
import { LoadingScreen } from '@/components/common/LoadingScreen'; // Đảm bảo đường dẫn đúng
import { ApiResponse } from '@/types/api';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (data: LoginResponse) => void;
  logout: () => void;
  fetchMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Hàm gọi API lấy thông tin user mới nhất
  const fetchMe = async () => {
    try {
      // axiosClient đã tự động gắn token từ LocalStorage (nếu có)
      const { data } = await axiosClient.get<ApiResponse<User>>('/auth/me');
      if (data.data) {
        setUser(data.data);
      }
    } catch (error) {
      console.error('Failed to fetch user:', error);
      // Nếu lỗi 401 (Unauthorized), axiosClient đã tự xử lý logout, ta chỉ cần clear state
      setUser(null);
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
    }
  };

  useEffect(() => {
    const initializeAuth = async () => {
      const token = localStorage.getItem('access_token');
      if (token) {
        await fetchMe();
      }
      setIsLoading(false);
    };

    initializeAuth();
  }, []);

  const login = (data: LoginResponse) => {
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('refresh_token', data.refresh_token);
    setUser(data.user);
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    setUser(null);
    // Điều hướng về trang login (Có thể dùng window.location hoặc navigate)
    window.location.href = '/login'; 
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, isLoading, login, logout, fetchMe }}>
      {isLoading ? (
        <LoadingScreen fullScreen text="Đang khởi tạo hệ thống..." />
      ) : (
        children
      )}
    </AuthContext.Provider>
  );
};

export const useAuthContext = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuthContext must be used within an AuthProvider');
  }
  return context;
};