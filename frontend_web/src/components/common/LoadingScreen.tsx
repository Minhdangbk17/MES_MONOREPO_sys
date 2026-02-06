import React from 'react';
import { Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface LoadingScreenProps {
  /**
   * Hiển thị toàn màn hình (fixed) hay chỉ nằm trong container (absolute/static)
   * Mặc định: false (nằm trong container)
   */
  fullScreen?: boolean;
  
  /**
   * Văn bản hiển thị bên dưới spinner
   * Mặc định: "Đang tải hệ thống..."
   */
  text?: string;
  
  className?: string;
}

export const LoadingScreen: React.FC<LoadingScreenProps> = ({ 
  fullScreen = false, 
  text = "Đang xử lý dữ liệu...",
  className 
}) => {
  return (
    <div 
      className={cn(
        "flex flex-col items-center justify-center bg-background/80 z-50",
        fullScreen ? "fixed inset-0 h-screen w-screen backdrop-blur-sm" : "w-full h-full min-h-[200px] flex-1",
        className
      )}
    >
      <div className="flex flex-col items-center gap-4">
        {/* Icon Spinner với animation quay vô tận */}
        <Loader2 className="h-10 w-10 animate-spin text-blue-600" />
        
        <p className="text-sm font-medium text-muted-foreground animate-pulse">
          {text}
        </p>
      </div>
    </div>
  );
};