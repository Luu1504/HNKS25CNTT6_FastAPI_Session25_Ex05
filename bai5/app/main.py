"""
FastAPI Backend Application for Smart File Submission Portal.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.exceptions import (
    PortalBaseException,
    portal_exception_handler,
    request_validation_exception_handler,
    global_exception_handler
)
from app.db.database import init_db
from app.services.storage_service import StorageService
from app.routers import files, storage

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Khởi tạo database và cấu trúc thư mục lưu trữ khi khởi động ứng dụng."""
    init_db()
    StorageService.ensure_directories()
    # Dọn dẹp các file tạm mồ côi (nếu có từ phiên trước)
    StorageService.cleanup_orphaned_temp_files(max_age_seconds=3600)
    yield

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Cấu hình CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Đăng ký các Exception Handlers chuẩn hóa
app.add_exception_handler(PortalBaseException, portal_exception_handler)
app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

# Đăng ký API Routers
app.include_router(files.router)
app.include_router(storage.router)

@app.get("/", tags=["Health & Info"])
def root():
    """Endpoint thông tin trạng thái hệ thống."""
    return {
        "success": True,
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "swagger_docs": "/docs",
        "redoc_docs": "/redoc",
        "description": "Cổng tiếp nhận và quản lý hồ sơ tài liệu thông minh (FastAPI Backend)."
    }
