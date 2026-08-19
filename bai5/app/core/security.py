"""
Security utilities: filename sanitization, path traversal prevention, and unique identifier generation.
"""
import os
import re
import time
import uuid
import unicodedata
from pathlib import Path
from typing import Tuple
from app.core.exceptions import PathTraversalException, UnnamedFileException

# Disallowed characters in filenames
DANGEROUS_CHARS_REGEX = re.compile(r'[\\/*?:"<>|#%&{}\$!\'+\@\^`~=\x00-\x1f]')
MULTIPLE_UNDERSCORES_REGEX = re.compile(r'_+')

def normalize_vietnamese_text(text: str) -> str:
    """Converts Vietnamese characters to ascii for safe filesystem storage."""
    text = unicodedata.normalize('NFD', text)
    text = re.sub(r'[\u0300-\u036f]', '', text)
    text = text.replace('đ', 'd').replace('Đ', 'D')
    return text

def sanitize_filename(filename: str = "") -> Tuple[str, str]:
    """
    Sanitizes an incoming original filename.
    Handles multiple dots safely, strips path traversal, converts special chars.
    Returns: (safe_stem, safe_extension)
    """
    if not filename or not isinstance(filename, str):
        raise UnnamedFileException("Tên file không được để trống hoặc None.")
    
    clean_name = filename.strip()
    if not clean_name:
        raise UnnamedFileException("Tên file chỉ chứa khoảng trắng.")
    
    # Strip any directory path components (e.g. ../../test.pdf or C:\test.pdf)
    clean_name = os.path.basename(clean_name)
    clean_name = clean_name.replace('\\', '/').split('/')[-1]
    
    # Separate stem and extension safely using Path
    # For multiple dots like 'my.cv.2026.final.pdf', suffix is '.pdf', stem is 'my.cv.2026.final'
    p = Path(clean_name)
    raw_ext = p.suffix.lower()
    raw_stem = p.stem
    
    # If the file had multiple dots (e.g., 'a.b.c.pdf'), keep dots inside stem as underscores or dots
    if not raw_stem:
        raw_stem = "file"
    
    # Normalize Vietnamese to ascii
    ascii_stem = normalize_vietnamese_text(raw_stem)
    
    # Replace spaces, dots, and dangerous chars with underscores
    safe_stem = DANGEROUS_CHARS_REGEX.sub('_', ascii_stem)
    safe_stem = safe_stem.replace(' ', '_').replace('.', '_')
    safe_stem = MULTIPLE_UNDERSCORES_REGEX.sub('_', safe_stem).strip('_')
    
    if not safe_stem:
        safe_stem = "uploaded_file"
        
    # Sanitize extension
    safe_ext = DANGEROUS_CHARS_REGEX.sub('', raw_ext).strip()
    if not safe_ext.startswith('.') and safe_ext:
        safe_ext = f".{safe_ext}"
        
    return safe_stem, safe_ext

def generate_server_filename(safe_stem: str, safe_ext: str) -> str:
    """
    Generates a guaranteed unique filename for storage on server.
    Format: {uuid4_hex[:12]}_{timestamp_seconds}_{safe_stem[:30]}{safe_ext}
    """
    unique_id = uuid.uuid4().hex[:12]
    timestamp = int(time.time())
    short_stem = safe_stem[:30] if safe_stem else "file"
    return f"{unique_id}_{timestamp}_{short_stem}{safe_ext}"

def validate_safe_path(target_path: Path, base_dir: Path) -> Path:
    """
    Validates that target_path is strictly inside base_dir to prevent Path Traversal attacks.
    Returns resolved absolute Path or raises PathTraversalException.
    """
    try:
        resolved_base = base_dir.resolve()
        resolved_target = target_path.resolve()
        
        # Check if resolved_target starts with resolved_base
        if not str(resolved_target).startswith(str(resolved_base)):
            raise PathTraversalException(
                f"Đường dẫn '{target_path}' nằm ngoài phạm vi thư mục cho phép '{base_dir}'."
            )
        return resolved_target
    except Exception as e:
        if isinstance(e, PathTraversalException):
            raise e
        raise PathTraversalException(f"Lỗi kiểm tra đường dẫn an toàn: {str(e)}")
