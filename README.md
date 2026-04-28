# 📄 PDF OCR Evaluator

A full-stack web application that extracts text from PDFs (typed **or** handwritten/scanned) using OCR and evaluates extraction accuracy using industry-standard NLP metrics — BLEU, ROUGE, METEOR, Precision, Recall, and more.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?style=flat-square&logo=fastapi)
![Tesseract](https://img.shields.io/badge/Tesseract-OCR-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat-square)

---

## 🚀 What It Does

1. **Upload a PDF** — supports both digital/typed PDFs and scanned/handwritten documents
2. **Auto-extracts text** — uses PyMuPDF for digital PDFs, falls back to Tesseract OCR for scanned ones
3. **You paste the correct text** — acts as the ground truth (answer key)
4. **Get a full accuracy report** — 7 metrics calculated + one final composite "% correct" score

---

## ✨ Features

- 🔍 **Smart OCR engine** — automatically detects if PDF is digital or scanned
- 🧠 **7 evaluation metrics** — Character Accuracy, Word F1, BLEU, ROUGE-1/2/L, METEOR
- 📊 **Composite score** — weighted average gives a single clean accuracy percentage
- 🖥️ **Clean web UI** — drag & drop upload, side-by-side text comparison
- ⚡ **Fast API** — 3 REST endpoints, JSON responses
- 🪟 **Cross-platform** — works on Windows, macOS, Linux

---

## 📁 Project Structure

```
pdf_evaluator/
├── app.py              # FastAPI server — routes and request handling
├── ocr_engine.py       # PDF text extraction (PyMuPDF + Tesseract)
├── metrics_engine.py   # All NLP evaluation metrics + scoring
├── requirements.txt    # Python dependencies
└── static/
    └── index.html      # Frontend UI (single file, no framework)
```

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Backend | FastAPI + Uvicorn | REST API server |
| PDF (digital) | PyMuPDF (`fitz`) | Extract text from typed PDFs |
| PDF (scanned) | Tesseract OCR + pdf2image | Extract text from scanned/handwritten PDFs |
| Image processing | Pillow | Enhance image quality before OCR |
| NLP metrics | NLTK | BLEU and METEOR scoring |
| ROUGE metrics | rouge-score | ROUGE-1, ROUGE-2, ROUGE-L scoring |
| Frontend | HTML / CSS / JS | Single-page UI, no framework |

---

## ⚙️ Installation & Setup

### Prerequisites

**1. Install Tesseract OCR**

- **Ubuntu/Debian:**
  ```bash
  sudo apt install tesseract-ocr poppler-utils
  ```
- **macOS:**
  ```bash
  brew install tesseract poppler
  ```
- **Windows:**
  - Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
  - Poppler: https://github.com/oschwartz10612/poppler-windows/releases
  - Add both to your system `PATH`

**2. Python 3.10+** — https://python.org

---

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/pdf-ocr-evaluator.git
cd pdf-ocr-evaluator

# 2. Create virtual environment
python -m venv venv

# 3. Activate it
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows

# 4. Install dependencies
pip install -r requirements.txt

# 5. Start the server
python app.py
```

Open your browser at **http://localhost:8000**

---

## 🧪 Usage

1. Open `http://localhost:8000` in your browser
2. **Upload a PDF** (drag & drop or click to browse)
3. Click **Extract Text** — the system reads the PDF automatically
4. **Paste the correct text** (ground truth) in the second box
5. Click **Calculate Scores**
6. View your full accuracy report with all 7 metrics and the final % score

---

## 📡 API Endpoints

| Method | Route | Description |
|---|---|---|
| `GET` | `/` | Serves the frontend UI |
| `POST` | `/extract` | Upload PDF → returns extracted text |
| `POST` | `/evaluate` | Submit extracted + ground truth → returns all scores |
| `POST` | `/extract-and-evaluate` | Single-shot: PDF + ground truth → full report |

### Example — `/extract`
```bash
curl -X POST http://localhost:8000/extract \
  -F "file=@your_document.pdf"
```

### Example — `/evaluate`
```bash
curl -X POST http://localhost:8000/evaluate \
  -F "extracted_text=the cat sat on the mat" \
  -F "ground_truth=the cat sat on the mat"
```

---

## 📊 Evaluation Metrics

| Metric | Weight | What It Measures |
|---|---|---|
| Character Accuracy | 25% | Exact character-level match rate |
| Word F1 | 20% | Balanced word precision and recall |
| BLEU | 15% | N-gram sequence overlap |
| ROUGE-1 | 15% | Unigram overlap (F1) |
| ROUGE-2 | 10% | Bigram overlap (F1) |
| ROUGE-L | 5% | Longest common subsequence |
| METEOR | 10% | Semantic + synonym-aware scoring |

**Final Score Interpretation:**

| Score | Rating |
|---|---|
| 90–100% | Excellent |
| 75–90% | Good |
| 55–75% | Fair |
| 35–55% | Poor |
| 0–35% | Very Poor |

---

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you'd like to change.

---

## 📜 License

MIT License — see [LICENSE](LICENSE) for details.
