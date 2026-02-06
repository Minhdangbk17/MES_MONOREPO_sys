import { useState, useEffect } from 'react';

/**
 * useDebounce Hook
 * @param value - Giá trị cần theo dõi (thường là search term)
 * @param delay - Thời gian trễ (ms)
 * @returns - Giá trị đã được debounce
 */
export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);

  useEffect(() => {
    // Thiết lập timer để cập nhật giá trị sau khoảng delay
    const handler = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    // Cleanup function: Xóa timer nếu value thay đổi trước khi hết giờ
    // (Đây là logic cốt lõi giúp ngăn chặn việc gọi API liên tục)
    return () => {
      clearTimeout(handler);
    };
  }, [value, delay]);

  return debouncedValue;
}