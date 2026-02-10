import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, Copy, Printer, Trash2, Loader2, AlertTriangle } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog"; // Đảm bảo bạn đã cài: npx shadcn-ui@latest add alert-dialog

// Hooks (React Query)
import { useDesignDetail, useDesignMutations } from "../hooks/useProductionDesign";

// Import các Section Components
import { GeneralInfoSection } from "../components/sections/GeneralInfoSection";
import { BOMSection } from "../components/sections/BOMSection";
import { TechnicalSpecsSection } from "../components/sections/TechnicalSpecsSection";
import { QualitySpecsSection } from "../components/sections/QualitySpecsSection";
import { DesignHistorySection } from "../components/sections/DesignHistorySection";

export const DesignDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  
  // 1. Fetch Data bằng React Query (Tự động cache & background update)
  const { data: apiResponse, isLoading, isError, error } = useDesignDetail(id!);
  
  // Unwrap dữ liệu từ API Response
  const design = apiResponse?.data;

  // 2. Mutations (Xử lý xóa)
  const { deleteDesign } = useDesignMutations();

  const handleDelete = () => {
    if (!id) return;
    deleteDesign.mutate(id, {
      onSuccess: () => {
        toast.success("Đã xóa thiết kế thành công");
        navigate("/production-designs"); // Quay về danh sách
      },
      onError: (err) => {
        toast.error("Không thể xóa: " + (err as any).message);
      }
    });
  };

  // 3. Loading State
  if (isLoading) {
    return (
      <div className="flex h-[50vh] items-center justify-center flex-col gap-3">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <span className="text-muted-foreground text-sm">Đang tải dữ liệu thiết kế...</span>
      </div>
    );
  }

  // 4. Error State
  if (isError || !design) {
    return (
      <div className="flex h-[50vh] items-center justify-center flex-col gap-4 text-center p-4">
        <div className="rounded-full bg-destructive/10 p-3">
          <AlertTriangle className="h-8 w-8 text-destructive" />
        </div>
        <div>
          <h3 className="text-lg font-semibold text-foreground">Không thể tải dữ liệu</h3>
          <p className="text-muted-foreground max-w-[400px]">
            {(error as any)?.message || "Thiết kế không tồn tại hoặc đã bị xóa."}
          </p>
        </div>
        <Button variant="outline" onClick={() => navigate("/production-designs")}>
          <ArrowLeft className="mr-2 h-4 w-4" /> Quay lại danh sách
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6 p-6 pb-20 animate-in fade-in duration-500">
      {/* --- HEADER TOOLBAR --- */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate("/production-designs")}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold tracking-tight text-foreground">
                {design.item_name}
              </h1>
              <span className="text-sm font-mono text-muted-foreground px-2 py-0.5 bg-muted rounded">
                {design.design_number}
              </span>
            </div>
            <p className="text-muted-foreground text-sm mt-1">
              Phiên bản: <span className="font-medium text-foreground">v{design.version}</span> 
              <span className="mx-2">•</span> 
              Trạng thái: <span className="capitalize text-foreground">{design.status}</span>
            </p>
          </div>
        </div>
        
        <div className="flex gap-2 w-full sm:w-auto">
          <Button variant="outline" size="sm" className="flex-1 sm:flex-none">
            <Copy className="mr-2 h-4 w-4" /> Sao chép
          </Button>
          <Button variant="outline" size="sm" className="flex-1 sm:flex-none">
            <Printer className="mr-2 h-4 w-4" /> In
          </Button>
          
          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button variant="destructive" size="sm" className="flex-1 sm:flex-none">
                <Trash2 className="mr-2 h-4 w-4" /> Xóa
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Bạn có chắc chắn muốn xóa?</AlertDialogTitle>
                <AlertDialogDescription>
                  Hành động này không thể hoàn tác. Thiết kế <strong>{design.design_number}</strong> sẽ bị xóa vĩnh viễn khỏi hệ thống.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Hủy bỏ</AlertDialogCancel>
                <AlertDialogAction 
                  onClick={handleDelete} 
                  className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                >
                  {deleteDesign.isPending ? "Đang xóa..." : "Xác nhận xóa"}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </div>
      </div>

      <Separator />

      {/* --- MAIN CONTENT --- */}
      <div className="grid gap-6">
        {/* Thông tin chung */}
        <GeneralInfoSection design={design} />
        
        {/* BOM (Bảng định mức) - Container Tabs */}
        <BOMSection design={design} />
        
        {/* Thông số kỹ thuật & Chất lượng (Layout 2 cột) */}
        <div className="grid md:grid-cols-2 gap-6">
          <TechnicalSpecsSection design={design} />
          <QualitySpecsSection design={design} />
        </div>

        {/* Lịch sử thay đổi */}
        <DesignHistorySection designId={design.id} />
      </div>
    </div>
  );
};