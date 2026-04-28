# PDF OCR Evaluator — Complete Project Documentation

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [System Architecture](#3-system-architecture)
4. [Tech Stack — Detailed](#4-tech-stack--detailed)
5. [File-by-File Breakdown](#5-file-by-file-breakdown)
6. [Workflow — End to End](#6-workflow--end-to-end)
7. [OCR Engine Deep Dive](#7-ocr-engine-deep-dive)
8. [Metrics Engine Deep Dive](#8-metrics-engine-deep-dive)
9. [API Design](#9-api-design)
10. [Frontend Design](#10-frontend-design)
11. [Scoring Logic](#11-scoring-logic)
12. [Terminology Glossary](#12-terminology-glossary)
13. [Limitations & Known Issues](#13-limitations--known-issues)
14. [Future Improvements](#14-future-improvements)

---

## 1. Project Overview

The PDF OCR Evaluator is a full-stack web application that solves a very specific problem: **how accurately did the computer read a PDF?**

You upload a PDF. The system extracts text from it. You provide the correct text (called ground truth). The system then mathematically measures how close the extraction was to the correct answer and gives you a final percentage score.

It handles both types of PDFs:
- **Digital/typed PDFs** — created in Word, Google Docs, LaTeX, etc. These have an actual text layer embedded in them.
- **Scanned/handwritten PDFs** — photos of documents, handwritten notes, or photocopied pages. These are essentially images — there is no text layer, only pixels.

---

## 2. Problem Statement

OCR (Optical Character Recognition) is never 100% perfect. A scanned document might have:
- Smudged ink or torn pages
- Unusual handwriting or fonts
- Low scan quality or skewed angles
- Mixed languages or symbols

Simply running OCR and looking at the output tells you nothing about *how good* that output is. You need a way to **quantify the quality**. That's exactly what this system does.

It borrows evaluation techniques from the field of **Natural Language Processing (NLP)** — specifically from machine translation and text summarisation — and applies them to the OCR problem.

---

## 3. System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                          Browser (User)                          │
│                     static/index.html                            │
│         Upload PDF │ Paste Ground Truth │ View Results           │
└─────────────────────────────┬────────────────────────────────────┘
                              │  HTTP (FormData / JSON)
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                     FastAPI Server (app.py)                      │
│                    Running on port 8000                          │
│                                                                  │
│   GET  /                 → Serves index.html                     │
│   POST /extract          → Calls ocr_engine.py                   │
│   POST /evaluate         → Calls metrics_engine.py              │
│   POST /extract-evaluate → Calls both                            │
└──────────┬──────────────────────────┬────────────────────────────┘
           │                          │
           ▼                          ▼
┌─────────────────────┐   ┌───────────────────────────┐
│   ocr_engine.py     │   │   metrics_engine.py        │
│                     │   │                            │
│  PyMuPDF            │   │  Character Accuracy        │
│  ↓ (if sparse)      │   │  Word Precision/Recall/F1  │
│  pdf2image          │   │  BLEU (NLTK)               │
│  ↓                  │   │  ROUGE-1/2/L (rouge-score) │
│  Pillow (enhance)   │   │  METEOR (NLTK)             │
│  ↓                  │   │  Composite Score           │
│  Tesseract OCR      │   │                            │
└─────────────────────┘   └───────────────────────────┘
```

The architecture is intentionally simple and modular:
- Each concern (serving, extracting, evaluating) is isolated in its own file
- The API layer (app.py) only coordinates — it does no business logic itself
- The OCR and metrics engines are pure functions — they can be imported and used independently of the web server

---

## 4. Tech Stack — Detailed

### FastAPI
FastAPI is a modern Python web framework. It is chosen over Flask for two reasons: it is significantly faster (built on Starlette and ASGI), and it automatically generates interactive API documentation at `/docs`. It uses Python type hints to validate inputs automatically.

### Uvicorn
Uvicorn is an ASGI (Asynchronous Server Gateway Interface) server. It is what actually runs your FastAPI application. When you run `python app.py`, FastAPI starts Uvicorn internally. Uvicorn handles all HTTP connections, passes requests to FastAPI, and sends responses back to the browser.

### PyMuPDF (fitz)
PyMuPDF is the gold standard Python library for working with PDF files. The `fitz` name comes from its C++ underlying library, MuPDF. It reads the embedded text layer of a PDF directly — no image conversion needed. This makes it extremely fast and accurate for typed documents. A typical 10-page PDF is processed in under a second.

### Tesseract OCR
Tesseract is an open-source OCR engine originally developed by HP in the 1980s and later maintained by Google. It uses LSTM (Long Short-Term Memory) neural networks to recognise characters from images. It is the most widely used open-source OCR engine in the world and supports over 100 languages. The Python wrapper `pytesseract` calls the Tesseract binary installed on your system.

### pdf2image + Poppler
`pdf2image` is a Python library that converts each page of a PDF into a PIL Image object. It internally uses `pdftoppm`, a command-line tool from the Poppler library. This is the step that bridges PyMuPDF failing (no text layer found) to Tesseract being able to read it (Tesseract needs an image, not a PDF).

### Pillow
Pillow is the Python Imaging Library. It is used to pre-process the images before passing them to Tesseract. The pre-processing pipeline is: convert to greyscale → sharpen edges → boost contrast → scale up if too small. Each step measurably improves Tesseract's character recognition accuracy.

### NLTK (Natural Language Toolkit)
NLTK is the foundational Python library for NLP tasks. This project uses it for:
- `word_tokenize()` — splits raw text into a list of individual words
- `sentence_bleu()` — calculates the BLEU score
- `meteor_score()` — calculates the METEOR score
- Downloading required language data (punkt tokenizer, wordnet lexical database)

### rouge-score
This is Google's official Python implementation of the ROUGE metric. It is more reliable than third-party ROUGE implementations. It calculates ROUGE-1, ROUGE-2, and ROUGE-L in one call and optionally applies stemming (reducing words to their root form — e.g. "running" → "run") for fairer comparison.

---

## 5. File-by-File Breakdown

### app.py — The Web Server

This file contains the FastAPI application instance and all route definitions. Its only job is to:
1. Receive an HTTP request
2. Validate the input (is it a PDF? is it non-empty?)
3. Call the appropriate engine function
4. Return the result as JSON

It deliberately contains no business logic. If you want to change how text is extracted, you change `ocr_engine.py`. If you want to change how scores are calculated, you change `metrics_engine.py`. `app.py` remains untouched.

Key design decision: the `/extract-and-evaluate` endpoint exists as a convenience route that chains both operations in a single HTTP request. The frontend currently uses the two-step approach (`/extract` then `/evaluate`) because it allows the user to see and edit the extracted text before scoring.

### ocr_engine.py — The Extraction Engine

This file contains four functions:

`_clean_text(text)` — A private helper that normalises whitespace in extracted text. Collapses multiple spaces into one, limits consecutive blank lines to two, and strips leading/trailing whitespace. This is important because both PyMuPDF and Tesseract can produce irregular whitespace.

`_preprocess_image(pil_img)` — A private helper that improves image quality before OCR. The pipeline: grayscale conversion (removes colour noise) → edge sharpening (makes character edges crisper) → contrast enhancement (makes text darker against background) → upscaling if width < 1000px (Tesseract performs better with larger images). These four steps combined can improve Tesseract accuracy by 15–30% on low-quality scans.

`extract_with_pymupdf(pdf_bytes)` — Reads the PDF binary, opens it with PyMuPDF, iterates over each page, extracts text, and joins all pages with double newlines. Returns the text and total character count.

`extract_with_tesseract(pdf_bytes)` — Converts each PDF page to a 300 DPI image using pdf2image, runs the pre-processing pipeline, then passes each image to Tesseract. Uses OEM 3 (LSTM neural network mode) and PSM 6 (assumes a uniform block of text — good for document pages).

`extract_text(pdf_bytes)` — The main public function. Runs PyMuPDF first, checks the average character count per page, and decides which extraction to use. The threshold of 50 characters per page is deliberately conservative: even a very sparse typed document typically has several hundred characters per page, while a scanned document returns 0 from PyMuPDF.

### metrics_engine.py — The Evaluation Engine

This file contains all the mathematical scoring logic. All functions except `evaluate()` are private.

`_normalize(text)` — Converts both texts to lowercase and collapses whitespace before any comparison. This ensures "Hello" and "hello" are not treated as different words.

`_tokenize(text)` — Converts normalised text into a list of word tokens using NLTK's word_tokenize. This handles punctuation correctly — "don't" becomes ["do", "n't"] rather than being split incorrectly.

`_char_level_metrics(reference, hypothesis)` — Strips all spaces and computes character counts using Python's Counter (a dictionary that counts occurrences). True positives are characters that appear in both texts (taking minimum counts). This produces character-level precision, recall, and accuracy.

`_word_level_metrics(ref_tokens, hyp_tokens)` — Same Counter-based approach but at the word level. Produces word precision, recall, and F1 score.

`_bleu_score(ref_tokens, hyp_tokens)` — Calls NLTK's sentence_bleu with equal weights for 1-gram, 2-gram, 3-gram, and 4-gram matching. Uses SmoothingFunction.method4 to avoid zero scores when short texts have no higher-order n-gram matches.

`_rouge_scores(reference, hypothesis)` — Calls the rouge_scorer library for ROUGE-1, ROUGE-2, and ROUGE-L. All three are returned as F-measures (which balance precision and recall). Stemming is enabled, so "extracted" and "extract" count as a match.

`_meteor(ref_tokens, hyp_tokens)` — Calls NLTK's meteor_score with the ground truth as a list of references and the hypothesis as a single list. METEOR internally handles stemming and synonym matching via WordNet.

`_composite_score(metrics)` — Takes the dictionary of all metric scores and applies the predefined weights to produce a single final percentage.

`evaluate(reference, hypothesis)` — The main public function. Calls all private functions and packages the results into a single dictionary with three keys: `metrics` (all 11 individual scores), `final_score` (the composite percentage), and `interpretation` (the text label).

### static/index.html — The Frontend

A single HTML file containing HTML structure, embedded CSS, and embedded JavaScript. No build tools, no npm, no framework. The design choices:
- The file is entirely self-contained — no external files except Google Fonts
- JavaScript uses the `fetch` API for HTTP requests — available in all modern browsers
- The `FormData` API is used to send files — the native way to upload files via JavaScript
- Results render by dynamically building HTML strings and setting `innerHTML` — simple and fast

---

## 6. Workflow — End to End

This section traces exactly what happens from the moment a user drops a PDF to the moment they see a score.

**Step 1: User selects a PDF**
The file input change event fires. The filename is displayed. The Extract button is enabled.

**Step 2: User clicks Extract Text**
JavaScript reads the file and constructs a FormData object. It sends a POST request to `/extract` with the PDF as form data. A loading spinner appears.

**Step 3: FastAPI receives /extract**
`app.py` receives the UploadFile object. It reads all bytes with `await file.read()`. It calls `extract_text(pdf_bytes)` from ocr_engine.py.

**Step 4: OCR Engine decides the method**
PyMuPDF opens the PDF bytes and extracts text. If the result has enough characters (≥50/page), it returns immediately. Otherwise it rasterises pages with pdf2image at 300 DPI, enhances each image with Pillow, and runs each image through Tesseract with OEM 3 PSM 6 config.

**Step 5: Extracted text returned to browser**
FastAPI returns a JSON object with `extracted_text`, `method_used`, `page_count`, and `char_count`. JavaScript populates the extracted text textarea and shows a success status bar indicating how many characters were found and which method was used.

**Step 6: User pastes ground truth**
The user manually types or pastes the correct version of the text into the second textarea.

**Step 7: User clicks Calculate Scores**
JavaScript reads both textareas and sends a POST request to `/evaluate` with both texts as form fields.

**Step 8: FastAPI receives /evaluate**
`app.py` receives both strings and calls `evaluate(reference, hypothesis)` from metrics_engine.py.

**Step 9: Metrics engine runs all calculations**
Both texts are normalised and tokenised. All 7 metrics are calculated. The composite score is computed. An interpretation string is assigned.

**Step 10: Results rendered in browser**
JavaScript receives the JSON response and renders: the big final score number (colour-coded green/yellow/red), all 11 individual metric cards, a side-by-side text comparison panel, and the extraction method badge.

---

## 7. OCR Engine Deep Dive

### Why two different extraction methods?

PDF files can store content in two fundamentally different ways.

A **digital PDF** is like a Word document saved as PDF — the text is stored as actual Unicode characters in the file's internal structure. PyMuPDF can read these characters directly, just like reading a text file. This is fast (milliseconds) and perfectly accurate.

A **scanned PDF** is just a container holding images. If you scanned a handwritten letter and saved it as a PDF, the file literally contains a JPEG image of your letter. There are no text characters stored anywhere. To extract text, you must first convert the page to an image, then use a neural network to recognise what characters the ink marks represent. This is OCR.

### Tesseract configuration explained

The system calls Tesseract with `--oem 3 --psm 6`.

**OEM (OCR Engine Mode):**
- 0 = Legacy Tesseract only (older algorithm)
- 1 = LSTM neural networks only
- 2 = Both combined
- 3 = Default (uses best available) — this is what the project uses

**PSM (Page Segmentation Mode):**
- PSM 6 = Assume a single uniform block of text
- This is appropriate for document pages where text fills the page in a regular layout
- Other modes exist for single lines (7), single words (8), circular text (9), etc.

### Image pre-processing impact

The four pre-processing steps have measurable effects:

Grayscale conversion eliminates colour information that confuses Tesseract. A blue ink pen on cream paper might cause Tesseract to see colour gradients — grayscale removes this entirely.

Sharpening increases the contrast at character edges. Slightly blurry scans (common with phone cameras or old scanners) have soft edges where characters fade into the background. Sharpening makes these edges crisp.

Contrast enhancement (factor 2.0) darkens dark areas and lightens light areas. This increases the separation between ink and paper background, which is exactly what Tesseract needs.

Upscaling to minimum 1000px width gives Tesseract more pixels per character to analyse. Tesseract's neural network was trained on relatively high-resolution images. Very small scans reduce per-character pixel density, reducing accuracy.

---

## 8. Metrics Engine Deep Dive

### Why use multiple metrics instead of just one?

No single metric captures everything. Each one has blind spots:

- **Character accuracy alone** ignores word boundaries. "thecat" and "the cat" differ only in a space, so character accuracy would be very high, but the words are wrong.
- **BLEU alone** penalises short outputs heavily and requires exact word matches — "automobile" and "car" score zero even though they mean the same thing.
- **ROUGE alone** is recall-focused — it rewards finding words from the reference but doesn't penalise inventing extra wrong words.
- **METEOR alone** is the most forgiving — it can give a high score even when the text has word order problems.

Using all seven together creates a more robust, balanced score that is harder to fool and more meaningful.

### BLEU score — how it actually works

BLEU checks n-gram overlap between the extracted text and the ground truth. An n-gram is a consecutive sequence of n words.

Example:
- Ground truth: "the cat sat on the mat"
- Extracted: "the cat sat on a mat"
- 1-gram overlap: 5 of 6 words match = 83%
- 2-gram overlap: "the cat", "cat sat", "sat on" match but "on the" does not = 75%
- 3-gram overlap: 3 of 4 triplets match = 75%
- 4-gram overlap: 2 of 3 quads match = 67%

BLEU is the geometric mean of these four precision scores (0.83 × 0.75 × 0.75 × 0.67)^(1/4) ≈ 0.75 = 75%.

The Smoothing Function (method4) handles the case where there are zero 3-gram or 4-gram matches in short texts — without smoothing, a single missing n-gram causes the entire BLEU score to become zero.

### ROUGE — three variants explained

**ROUGE-1** counts single-word (unigram) overlap. The most basic and most forgiving.

**ROUGE-2** counts two-word (bigram) overlap. Stricter — "sat on" must appear in both texts as a phrase, not just "sat" and "on" individually.

**ROUGE-L** finds the longest common subsequence (LCS) — the longest sequence of words that appears in both texts in the same order, even if not contiguous. This is different from n-grams because it is not limited to adjacent words. Example: in "the cat quickly sat" and "the cat sat", the LCS is "the cat sat" (length 3), even though "quickly" interrupts it in the first text.

### METEOR — what makes it different

METEOR was built to address BLEU's weaknesses. It does three things the others do not:

1. **Stemming** — reduces words to their base form before comparing. "extracting" and "extracted" both become "extract" and count as a match.

2. **Synonym matching via WordNet** — WordNet is a large English lexical database where words are grouped by meaning. METEOR knows that "car" and "automobile" are synonyms and gives partial credit for this match.

3. **Chunk penalty** — it penalises fragmented matches. If the words appear in the same order in both texts, the score is higher than if the same words appear scattered in different order. This rewards coherent text over random word salad.

---

## 9. API Design

### Why REST and not WebSocket or GraphQL?

The operations here are simple request-response: you send data, you get an answer. REST is the right choice. WebSocket would be overkill (it is designed for ongoing two-way communication). GraphQL adds unnecessary complexity for three simple endpoints.

### Why FormData instead of JSON for file upload?

JSON cannot natively encode binary data (like a PDF file) without Base64 encoding, which increases the size by ~33%. FormData is the standard HTTP mechanism for file uploads — the browser handles encoding natively and the server (FastAPI with python-multipart) handles decoding natively.

### Endpoint design decisions

`/extract` exists as a standalone route so the user can see the extracted text before evaluating it. This is important for user trust — they can verify the extraction looks reasonable before asking the system to score it.

`/evaluate` accepts plain text strings, not files. This means you can use it completely independently of the OCR functionality — you could paste any two texts and score them against each other.

`/extract-and-evaluate` exists for programmatic/API use cases where you want a single call from a script or integration.

---

## 10. Frontend Design

The frontend is deliberately a single HTML file with no build tools or external frameworks. The reasons:

- **Zero setup** — there is no `npm install` step, no bundler, no compilation. The file just works.
- **Portable** — you can send this one file to anyone and it will run in a browser.
- **Transparent** — everything is in one place. No hunting across component files to understand what happens when a button is clicked.

### Key JavaScript patterns used

**FormData API** — Used to construct multipart form submissions. The browser handles all encoding. You append a File object directly without any conversion.

**Fetch API** — The modern replacement for XMLHttpRequest. Uses Promises for async handling. The pattern used is: `await fetch(url, options)` which waits for the response, then `await res.json()` which parses the JSON body.

**DataTransfer for drag-and-drop** — When a file is dragged onto the upload zone, the browser provides it via `event.dataTransfer.files`. To sync this with the hidden file input element, a new DataTransfer object is constructed and its file list is assigned to the input's `.files` property.

**Dynamic HTML rendering** — Results are rendered by building HTML strings with template literals and assigning to `.innerHTML`. For a project of this size, this is simpler than using a virtual DOM or any reactive framework.

---

## 11. Scoring Logic

### Composite score formula

```
Final Score = (char_accuracy × 0.25)
            + (word_f1 × 0.20)
            + (bleu × 0.15)
            + (rouge1_f × 0.15)
            + (rouge2_f × 0.10)
            + (rougeL_f × 0.05)
            + (meteor × 0.10)
```

### Weight rationale

Character accuracy (25%) is the highest weight because it is the most direct measure of raw OCR quality. Every misread letter counts against this score.

Word F1 (20%) is next because word-level accuracy is what ultimately matters for reading comprehension. A document where every word is correct is a good OCR result regardless of rare character errors.

BLEU (15%) catches word-order issues and phrase-level errors that character and word metrics might miss.

ROUGE-1 (15%) is word overlap recall — ensures the extracted text actually contains the words from the reference.

ROUGE-2 (10%) tests phrase accuracy — are two-word phrases preserved correctly?

METEOR (10%) adds semantic flexibility — useful when OCR produces near-synonyms or similar words.

ROUGE-L (5%) gets the lowest weight because its LCS metric overlaps significantly with ROUGE-1 and adds limited additional signal for this use case.

---

## 12. Terminology Glossary

**OCR (Optical Character Recognition)** — The process of converting an image containing text into machine-readable text characters.

**Ground Truth** — The correct, manually verified version of a text. Used as the reference for all metric calculations.

**Corpus** — A body of text. In NLP, metrics are often computed over a corpus (many documents) but this project works at the document level.

**Tokenisation** — Splitting raw text into individual units (tokens). For this project, tokens are words and punctuation marks.

**N-gram** — A contiguous sequence of N tokens from a text. Unigram = 1 word, bigram = 2 words, trigram = 3 words.

**Precision** — Of everything the model produced, what fraction was correct? (True positives / (True positives + False positives))

**Recall** — Of everything that should have been produced, what fraction did the model actually produce? (True positives / (True positives + False negatives))

**F1 Score** — Harmonic mean of Precision and Recall. Formula: 2PR / (P+R). Gives a single balanced number when both P and R matter.

**BLEU** — Bilingual Evaluation Understudy. An n-gram precision metric originally designed for machine translation evaluation.

**ROUGE** — Recall-Oriented Understudy for Gisting Evaluation. A set of metrics designed for text summarisation evaluation.

**METEOR** — Metric for Evaluation of Translation with Explicit ORdering. Extends BLEU with stemming and synonym awareness.

**Stemming** — Reducing a word to its root form. "running", "runs", "runner" all stem to "run".

**WordNet** — A large English lexical database where words are grouped into sets of synonyms (synsets) with semantic relationships between them. Used by METEOR.

**LCS (Longest Common Subsequence)** — The longest sequence of elements that appears in the same order in two sequences, not necessarily contiguously.

**DPI (Dots Per Inch)** — Resolution of a rasterised image. Higher DPI = more pixels per character = better OCR accuracy. This project uses 300 DPI for Tesseract input.

**PSM (Page Segmentation Mode)** — A Tesseract setting that tells it how the text is laid out on the page.

**OEM (OCR Engine Mode)** — A Tesseract setting that selects which algorithm to use. OEM 3 (default) uses the LSTM neural network.

**ASGI (Asynchronous Server Gateway Interface)** — The Python standard interface for async web servers. FastAPI is ASGI-compatible; Uvicorn is the ASGI server that runs it.

**REST (Representational State Transfer)** — An architectural style for web APIs using standard HTTP methods (GET, POST, PUT, DELETE) and stateless request/response cycles.

**FormData** — A browser API for constructing key-value pairs (including file uploads) to send via HTTP POST, encoded as `multipart/form-data`.

**Weighted Average** — An average where each value contributes proportionally to a pre-assigned weight. The weights must sum to 1.0 (100%).

---

## 13. Limitations & Known Issues

**Handwriting quality dependency** — Tesseract accuracy varies significantly with handwriting quality. Neat, well-spaced handwriting achieves 70–85% character accuracy. Cursive, rushed, or irregular handwriting may fall below 50%.

**Language support** — The project is configured for English by default. Tesseract supports other languages but requires language data packages to be installed separately (`tesseract-ocr-[lang]` packages on Linux).

**Multi-column layouts** — Documents with multiple columns (newspapers, academic papers) may have text extracted in the wrong order by both PyMuPDF and Tesseract. PSM 6 assumes a single text block.

**Tables and forms** — Tabular data loses its structure during extraction. Cell content may be extracted but the spatial relationship between cells is lost.

**Ground truth quality** — The system is only as good as the ground truth you provide. Typos in the ground truth will lower the score even if OCR was perfect.

**Large PDFs** — Tesseract processes each page sequentially. A 100-page scanned document may take several minutes to process. No progress indicator is shown during long extractions.

**PDF protection** — Password-protected PDFs cannot be opened by PyMuPDF without the password. The system will return an error.

---

## 14. Future Improvements

**Add language selection** — Allow users to specify the document language for Tesseract, improving accuracy for non-English documents.

**Progress bar for long PDFs** — Use Server-Sent Events or WebSocket to stream per-page progress updates to the frontend during Tesseract processing.

**Batch processing** — Allow uploading multiple PDFs at once and downloading results as a CSV.

**Export report** — Add a button to download the evaluation report as a PDF with charts.

**Side-by-side diff view** — Highlight specific words that differ between extracted and ground truth text, similar to a code diff tool.

**Confidence scores** — Tesseract can output per-character confidence scores. These could be used to highlight uncertain characters in the extracted text.

**Claude AI integration** — After extraction, use Claude's API to automatically correct likely OCR errors using context. Compare pre- and post-correction accuracy.

**Database storage** — Store extraction results and scores in SQLite to track accuracy trends across multiple documents over time.

**Docker support** — Package the entire application (including Tesseract and Poppler) into a Docker container so it can be deployed anywhere with a single command.
