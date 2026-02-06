import React from 'react';
import { cn } from '@/lib/utils';

interface PageHeaderProps {
  /** Tiêu đề chính của trang (H1) */
  title: string;
  
  /** Mô tả ngắn gọn về chức năng của trang */
  description?: string;
  
  /** * Khu vực chứa các nút hành động (Button, Filter...) 
   * Sẽ được đẩy sang bên phải 
   */
  children?: React.ReactNode;
  
  className?: string;
}

export const PageHeader: React.FC<PageHeaderProps> = ({ 
  title, 
  description, 
  children, 
  className 
}) => {
  return (
    <div className={cn("flex flex-col gap-4 pb-6 md:flex-row md:items-center md:justify-between", className)}>
      <div className="space-y-1.5">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {title}
        </h1>
        {description && (
          <p className="text-sm text-muted-foreground">
            {description}
          </p>
        )}
      </div>
      
      {/* Khu vực Action (Nút bấm) */}
      {children && (
        <div className="flex items-center gap-2">
          {children}
        </div>
      )}
    </div>
  );
};