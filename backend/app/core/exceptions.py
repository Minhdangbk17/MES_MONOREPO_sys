# app/core/exceptions.py
import logging
import uuid
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException, RequestValidationError

# Cấu hình logging để ghi lại lỗi hệ thống
logger = logging.getLogger("app.exceptions")

async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Xử lý các lỗi HTTPException (400, 401, 403, 404,...)
    Trả về định dạng JSON chuẩn cho Frontend.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "code": exc.status_code,
            "message": exc.detail,
            "type": "HTTP_ERROR"
        },
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Xử lý lỗi Pydantic Validation (422 Unprocessable Entity).
    Biến các thông báo lỗi kỹ thuật thành thông báo thân thiện.
    """
    errors = []
    for error in exc.errors():
        # error['loc'] thường là ('body', 'email') hoặc ('query', 'limit')
        field = " -> ".join([str(x) for x in error.get("loc", [])])
        msg = error.get("msg")
        errors.append(f"Lỗi tại [{field}]: {msg}")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "code": 422,
            "message": "Dữ liệu gửi lên không hợp lệ.",
            "details": errors,
            "type": "VALIDATION_ERROR"
        },
    )

async def global_exception_handler(request: Request, exc: Exception):
    """
    Xử lý tất cả các lỗi chưa được bắt (500 Internal Server Error).
    Ghi log kèm Request ID để Developer dễ tra cứu nhưng không trả về stack trace cho Client.
    """
    # Lấy request_id từ session.info (đã set ở database.py) hoặc tạo mới
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    # Ghi log chi tiết lỗi vào hệ thống (Console/File)
    logger.error(
        f"CRITICAL_ERROR | RequestID: {request_id} | Path: {request.url.path} | Error: {str(exc)}", 
        exc_info=True
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "code": 500,
            "message": "Lỗi hệ thống nội bộ. Vui lòng liên hệ Admin với mã lỗi bên dưới.",
            "request_id": request_id,
            "type": "SERVER_ERROR"
        },
    )