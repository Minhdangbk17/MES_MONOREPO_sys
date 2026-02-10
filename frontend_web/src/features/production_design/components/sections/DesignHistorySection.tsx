import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { History } from "lucide-react";
import { designApi } from "../../api/designApi"; // <--- IMPORT MỚI

interface DesignHistorySectionProps {
  designId: string;
}

export const DesignHistorySection = ({ designId }: DesignHistorySectionProps) => {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        // Axios trả về object { data: { success, data, ... } }
        // Ta cần lấy data.data (payload thật sự)
        const response = await designApi.getHistory(designId);
        setLogs(response.data.data || []);
      } catch (error) {
        console.error("Failed to fetch design history", error);
        setLogs([]);
      } finally {
        setLoading(false);
      }
    };

    if (designId) {
      fetchHistory();
    }
  }, [designId]);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center gap-2">
        <History className="w-5 h-5 text-muted-foreground" />
        <CardTitle>Lịch sử thay đổi</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="text-sm text-muted-foreground">Đang tải lịch sử...</div>
        ) : logs.length === 0 ? (
          <div className="text-sm text-muted-foreground">Chưa có lịch sử thay đổi.</div>
        ) : (
          <div className="space-y-4">
            {logs.map((log, index) => (
              <div key={index} className="flex flex-col gap-1 border-b pb-3 last:border-0 last:pb-0">
                <div className="flex justify-between items-start">
                  <span className="font-medium text-sm">{log.action || "Cập nhật"}</span>
                  <span className="text-xs text-muted-foreground">
                    {new Date(log.created_at).toLocaleString('vi-VN')}
                  </span>
                </div>
                <div className="text-sm text-muted-foreground">
                  Thực hiện bởi: <span className="text-foreground font-medium">{log.user_name || log.user_id || "Hệ thống"}</span>
                </div>
                {log.details && (
                  <div className="text-xs bg-muted p-2 rounded mt-1 font-mono text-muted-foreground overflow-x-auto">
                    {typeof log.details === 'string' ? log.details : JSON.stringify(log.details)}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};