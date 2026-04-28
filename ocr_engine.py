"""
ocr_engine.py
Handles PDF text extraction:
  1. PyMuPDF  → fast, accurate for digital/typed PDFs
  2. Tesseract → fallback for scanned / handwritten PDFs
"""

import fitz  # PyMuPDF
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import io
import re


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #

def _clean_text(text: str) -> str:
    """Normalise whitespace and remove junk characters."""
    text = re.sub(r'[ \t]+', ' ', text)          # collapse horizontal whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)        # max 2 consecutive newlines
    text = text.strip()
    return text


def _preprocess_image(pil_img: Image.Image) -> Image.Image:
    """Enhance image quality before OCR for better Tesseract accuracy."""
    # Convert to greyscale
    img = pil_img.convert('L')
    # Sharpen
    img = img.filter(ImageFilter.SHARPEN)
    # Increase contrast
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)
    # Scale up if small (helps Tesseract)
    w, h = img.size
    if w < 1000:
        scale = 1000 / w
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    return img


# --------------------------------------------------------------------------- #
#  Core extraction functions
# --------------------------------------------------------------------------- #

def extract_with_pymupdf(pdf_bytes: bytes) -> tuple[str, int]:
    """
    Extract text using PyMuPDF (best for digital/typed PDFs).
    Returns (text, total_chars_found).
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages_text = []
    for page in doc:
        pages_text.append(page.get_text("text"))
    doc.close()
    full_text = "\n\n".join(pages_text)
    return _clean_text(full_text), len(full_text.strip())


def extract_with_tesseract(pdf_bytes: bytes) -> str:
    """
    Rasterise each PDF page → run Tesseract OCR.
    Best for scanned / handwritten PDFs.
    """
    # Import here so missing pdf2image doesn't break digital-only use
    from pdf2image import convert_from_bytes

    images = convert_from_bytes(pdf_bytes, dpi=300)
    pages_text = []

    # Tesseract config: OEM 3 (LSTM), PSM 6 (assume uniform block of text)
    tess_config = r'--oem 3 --psm 6'

    for img in images:
        processed = _preprocess_image(img)
        text = pytesseract.image_to_string(processed, config=tess_config)
        pages_text.append(text)

    full_text = "\n\n".join(pages_text)
    return _clean_text(full_text)


# --------------------------------------------------------------------------- #
#  Main public function
# --------------------------------------------------------------------------- #

def extract_text(pdf_bytes: bytes) -> dict:
    """
    Smart extraction:
      - Try PyMuPDF first.
      - If extracted text is too sparse (< 50 chars/page on average),
        assume scanned/handwritten and fall back to Tesseract.

    Returns a dict with:
      extracted_text  : str
      method_used     : "digital" | "ocr" | "ocr_fallback"
      page_count      : int
      char_count      : int
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_count = len(doc)
    doc.close()

    digital_text, char_count = extract_with_pymupdf(pdf_bytes)
    avg_chars_per_page = char_count / max(page_count, 1)

    if avg_chars_per_page >= 50:
        # Rich digital text found – use as-is
        return {
            "extracted_text": digital_text,
            "method_used": "digital",
            "page_count": page_count,
            "char_count": len(digital_text),
        }

    # Sparse/empty – fall back to Tesseract
    try:
        ocr_text = extract_with_tesseract(pdf_bytes)
        method = "ocr_fallback" if char_count > 0 else "ocr"
        return {
            "extracted_text": ocr_text,
            "method_used": method,
            "page_count": page_count,
            "char_count": len(ocr_text),
        }
    except Exception as e:
        # If Tesseract fails, return whatever PyMuPDF gave us
        return {
            "extracted_text": digital_text,
            "method_used": "digital_only",
            "page_count": page_count,
            "char_count": len(digital_text),
            "warning": str(e),
        }
