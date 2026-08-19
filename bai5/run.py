"""
Application CLI Runner for Smart File Submission Portal.
"""
import uvicorn

if __name__ == "__main__":
    print("==================================================================")
    print("  Starting Smart File Submission Portal (FastAPI Backend)")
    print("  Swagger UI: http://localhost:8000/docs")
    print("  ReDoc:      http://localhost:8000/redoc")
    print("==================================================================")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
