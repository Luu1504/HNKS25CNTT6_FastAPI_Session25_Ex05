"""
File validation engine: Magic bytes inspection, MIME sniffing, and security checks.
"""
from pathlib import Path
from typing import Optional, Tuple
import filetype

from app.core.config import settings
from app.core.exceptions import (
    InvalidDocumentTypeException,
    InvalidFileExtensionException,
    MimeMismatchException,
    EmptyFileException
)

# Known Magic Byte signatures
MAGIC_SIGNATURES = {
    "pdf": [b"%PDF-"],
    "png": [b"\x89PNG\r\n\x1a\n"],
    "jpeg": [b"\xff\xd8\xff"],
    "zip": [b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"],
    "rar": [b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00"],
    "doc_legacy": [b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"],  # OLE Compound Document (doc)
}

# Dangerous executable signatures to block
DANGEROUS_SIGNATURES = [
    (b"MZ", "Windows Executable/DLL (.exe, .dll)"),
    (b"\x7fELF", "Linux ELF Binary"),
    (b"\xca\xfe\xba\xbe", "Mach-O / Java Class Binary"),
    (b"<!DOCTYPE", "HTML/XML Script"),
    (b"<script", "JavaScript Script"),
    (b"<?php", "PHP Script"),
]

def sniff_file_header(header_bytes: bytes) -> Optional[str]:
    """Sniffs raw bytes for known common file signatures."""
    if not header_bytes:
        return None
        
    if header_bytes.startswith(b"%PDF-"):
        return "application/pdf"
    if header_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header_bytes.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        return "application/zip"
    if header_bytes.startswith((b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00")):
        return "application/x-rar-compressed"
    if header_bytes.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "application/msword"
        
    return None

def detect_file_type_and_mime(file_path: Path) -> Tuple[str, str]:
    """
    Inspects physical file on disk to determine actual MIME type and extension.
    Reads file header bytes directly + uses filetype library.
    Returns: (detected_mime, detected_ext)
    """
    if not file_path.exists() or file_path.stat().st_size == 0:
        raise EmptyFileException("File trên máy chủ bị rỗng hoặc không tồn tại.")
        
    with open(file_path, "rb") as f:
        header_bytes = f.read(2048)
        
    # Check for dangerous/executable signatures
    for sig, desc in DANGEROUS_SIGNATURES:
        if header_bytes.startswith(sig):
            raise MimeMismatchException(
                detected_mime=desc,
                expected_mimes=[],
                message=f"Phát hiện file thực thi hoặc script độc hại giả mạo: {desc}."
            )
            
    # Use filetype library
    kind = filetype.guess(str(file_path))
    if kind is not None:
        return kind.mime, f".{kind.extension}"
        
    # Fallback to direct byte signature sniffing
    sniffed_mime = sniff_file_header(header_bytes)
    if sniffed_mime:
        ext_map = {
            "application/pdf": ".pdf",
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "application/zip": ".zip",
            "application/x-rar-compressed": ".rar",
            "application/msword": ".doc"
        }
        return sniffed_mime, ext_map.get(sniffed_mime, ".bin")
        
    return "application/octet-stream", ".bin"

def validate_uploaded_file_rules(
    file_path: Path,
    document_type: str,
    safe_ext: str,
    client_content_type: Optional[str] = None
) -> str:
    """
    Comprehensive verification against business rules for the given document_type.
    1. Checks if document_type is configured.
    2. Checks if file extension is allowed.
    3. Checks real physical file magic bytes & MIME against allowed MIME list.
    4. Ensures file is not a disguised executable/script.
    Returns: verified detected_mime string.
    """
    rules = settings.DOCUMENT_RULES.get(document_type)
    if not rules:
        raise InvalidDocumentTypeException(
            document_type=document_type,
            allowed_types=list(settings.DOCUMENT_RULES.keys())
        )
        
    allowed_extensions = rules["allowed_extensions"]
    allowed_mimes = rules["allowed_mimes"]
    
    # 1. Extension check
    if safe_ext.lower() not in [ext.lower() for ext in allowed_extensions]:
        raise InvalidFileExtensionException(
            extension=safe_ext,
            allowed_extensions=allowed_extensions,
            document_type=document_type
        )
        
    # 2. Magic bytes / MIME sniffing
    detected_mime, detected_ext = detect_file_type_and_mime(file_path)
    
    # Special handling for Office DOCX (which is internally a ZIP package)
    is_docx = safe_ext.lower() == ".docx" and detected_mime in ["application/zip", "application/x-zip-compressed", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
    
    # Check if detected_mime matches any allowed mime
    mime_matched = detected_mime in allowed_mimes or is_docx
    
    # If extension is pdf, ensure detected mime is pdf
    if safe_ext.lower() == ".pdf" and detected_mime != "application/pdf":
        raise MimeMismatchException(
            detected_mime=detected_mime,
            expected_mimes=["application/pdf"],
            message=f"File có đuôi .pdf nhưng nội dung nhị phân thực tế là {detected_mime}."
        )
        
    # If extension is image, ensure detected mime is image
    if safe_ext.lower() in [".png", ".jpg", ".jpeg"] and not detected_mime.startswith("image/"):
        raise MimeMismatchException(
            detected_mime=detected_mime,
            expected_mimes=["image/png", "image/jpeg"],
            message=f"File có đuôi ảnh ({safe_ext}) nhưng nội dung thực tế không phải là ảnh hợp lệ ({detected_mime})."
        )
        
    if not mime_matched and detected_mime != "application/octet-stream":
        raise MimeMismatchException(
            detected_mime=detected_mime,
            expected_mimes=allowed_mimes,
            message=f"Loại MIME thực tế ({detected_mime}) không được chấp nhận cho loại tài liệu '{document_type}'."
        )
        
    # Return normalized MIME
    if is_docx:
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return detected_mime
