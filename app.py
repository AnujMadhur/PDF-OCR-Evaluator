"""
app.py  –  FastAPI backend for PDF OCR Evaluator
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn
import os

from ocr_engine import extract_text
from metrics_engine import evaluate

app = FastAPI(title="PDF OCR Evaluator")

# Serve frontend
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")


# ------------------------------------------------------------------ #
#  /extract  –  upload PDF, get extracted text back
# ------------------------------------------------------------------ #
@app.post("/extract")
async def extract(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    pdf_bytes = await file.read()
    if len(pdf_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    result = extract_text(pdf_bytes)
    return result


# ------------------------------------------------------------------ #
#  /evaluate  –  compare extracted text vs ground truth
# ------------------------------------------------------------------ #
@app.post("/evaluate")
async def evaluate_endpoint(
    extracted_text: str = Form(...),
    ground_truth:   str = Form(...),
):
    if not extracted_text.strip():
        raise HTTPException(status_code=400, detail="Extracted text is empty.")
    if not ground_truth.strip():
        raise HTTPException(status_code=400, detail="Ground truth text is empty.")

    result = evaluate(reference=ground_truth, hypothesis=extracted_text)
    return result


# ------------------------------------------------------------------ #
#  /extract-and-evaluate  –  single-shot: upload PDF + ground truth
# ------------------------------------------------------------------ #
@app.post("/extract-and-evaluate")
async def extract_and_evaluate(
    file:         UploadFile = File(...),
    ground_truth: str        = Form(...),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    pdf_bytes = await file.read()
    extraction = extract_text(pdf_bytes)
    evaluation = evaluate(
        reference=ground_truth,
        hypothesis=extraction["extracted_text"]
    )

    return {
        **extraction,
        **evaluation,
    }


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
