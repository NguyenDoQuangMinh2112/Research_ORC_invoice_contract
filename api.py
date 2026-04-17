import os
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile


os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")


app = FastAPI(
    title="AI Doc Parser API",
    version="1.0.0",
    description="REST API for invoice extraction from PDF files.",
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


def _save_upload_pdf(uploaded_file: UploadFile):
    filename = uploaded_file.filename or "invoice.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    upload_dir = Path("data") / "invoices" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    upload_path = upload_dir / f"upload_{uuid4().hex}.pdf"
    content = uploaded_file.file.read()

    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    with upload_path.open("wb") as f:
        f.write(content)

    return upload_path


@app.post("/api/v1/invoices/extract")
def extract_invoice(file: UploadFile = File(...)):
    upload_path = _save_upload_pdf(file)

    try:
        from pipelines.invoice_pipeline import process_invoice

        result = process_invoice(str(upload_path))
        return {"success": "error" not in result, "result": result}

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    finally:
        upload_path.unlink(missing_ok=True)
