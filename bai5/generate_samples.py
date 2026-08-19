"""
Generates test fixture sample files for testing Smart File Submission Portal.
"""
import zipfile
import io
from pathlib import Path

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_files"
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

def generate_samples():
    # 1. Valid Minimal PDF
    pdf_content = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\nendobj\nxref\n0 4\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n0000000117 00000 n \ntrailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n190\n%%EOF\n"
    with open(SAMPLE_DIR / "sample_cv.pdf", "wb") as f:
        f.write(pdf_content)

    # 2. Valid PNG (1x1 pixel PNG)
    png_content = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
        b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    with open(SAMPLE_DIR / "sample_certificate.png", "wb") as f:
        f.write(png_content)

    # 3. Valid ZIP Archive (Portfolio)
    zip_path = SAMPLE_DIR / "sample_portfolio.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("portfolio_summary.txt", "Du an xay dung Smart File Submission Portal.")
        zf.writestr("code_demo.py", "print('Hello World from SmartHire')")

    # 4. Valid DOCX (ZIP package with standard word document structure)
    docx_path = SAMPLE_DIR / "sample_assignment.docx"
    with zipfile.ZipFile(docx_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>')
        zf.writestr("word/document.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Bai test FastAPI</w:t></w:r></w:p></w:body></w:document>')

    # 5. Fake Resume: Named .pdf but containing malicious executable header (MZ) or plain text
    with open(SAMPLE_DIR / "fake_resume_as_pdf.pdf", "wb") as f:
        f.write(b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00This is a fake PE binary posing as PDF!")

    # 6. Empty File (0 bytes)
    with open(SAMPLE_DIR / "empty_file.pdf", "wb") as f:
        pass  # 0 bytes

    # 7. File with multiple dots in filename
    with open(SAMPLE_DIR / "my.profile.final.v2.pdf", "wb") as f:
        f.write(pdf_content)

    print("Sample files successfully generated in:", SAMPLE_DIR)

if __name__ == "__main__":
    generate_samples()
