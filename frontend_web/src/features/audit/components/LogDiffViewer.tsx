import React from 'react';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { ArrowRight } from 'lucide-react';

interface LogDiffViewerProps {
  oldValues?: Record<string, any>;
  newValues?: Record<string, any>;
  action: string;
}

export const LogDiffViewer = ({ oldValues, newValues, action }: LogDiffViewerProps) => {
  if (action === 'DELETE') {
    return (
      <div className="p-4 bg-red-50 text-red-800 rounded border border-red-200">
        <h4 className="font-bold mb-2">Dữ liệu đã xóa:</h4>
        <pre className="text-xs">{JSON.stringify(oldValues, null, 2)}</pre>
      </div>
    );
  }

  if (action === 'CREATE') {
    return (
      <div className="p-4 bg-green-50 text-green-800 rounded border border-green-200">
        <h4 className="font-bold mb-2">Dữ liệu khởi tạo:</h4>
        <pre className="text-xs">{JSON.stringify(newValues, null, 2)}</pre>
      </div>
    );
  }

  // Logic xử lý UPDATE: Chỉ hiện các field thay đổi
  const getChanges = () => {
    if (!oldValues || !newValues) return [];
    const keys = new Set([...Object.keys(oldValues), ...Object.keys(newValues)]);
    const changes: any[] = [];

    keys.forEach(key => {
      const oldV = oldValues[key];
      const newV = newValues[key];
      // So sánh đơn giản (primitive)
      if (JSON.stringify(oldV) !== JSON.stringify(newV)) {
        changes.push({ key, oldV, newV });
      }
    });
    return changes;
  };

  const changes = getChanges();

  if (changes.length === 0) return <div className="text-gray-500 italic">Không có thay đổi dữ liệu nào.</div>;

  return (
    <ScrollArea className="h-[300px] w-full rounded-md border p-4">
      <table className="w-full text-sm">
        <thead className="text-xs text-gray-500 uppercase bg-gray-50 sticky top-0">
          <tr>
            <th className="px-2 py-2 text-left">Trường thông tin</th>
            <th className="px-2 py-2 text-left text-red-600">Giá trị cũ</th>
            <th className="px-2 py-2"></th>
            <th className="px-2 py-2 text-left text-green-600">Giá trị mới</th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {changes.map((change) => (
            <tr key={change.key} className="hover:bg-slate-50">
              <td className="px-2 py-3 font-medium font-mono text-slate-700">{change.key}</td>
              <td className="px-2 py-3 text-red-600 break-all max-w-[150px]">
                {JSON.stringify(change.oldV)}
              </td>
              <td className="px-2 py-3 text-center text-slate-400">
                <ArrowRight className="h-4 w-4" />
              </td>
              <td className="px-2 py-3 text-green-600 font-bold break-all max-w-[150px]">
                {JSON.stringify(change.newV)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollArea>
  );
};