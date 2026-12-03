# DocMate

DocMate is a local Retrieval-Augmented Generation (RAG) web app for college courses. Students upload course PDFs and ask questions; DocMate answers **only** from the uploaded PDFs and cites the exact file name and page number for every fact.

## Features
- **PDF Ingestion**: Extracts text page-by-page with PyMuPDF and splits it into sentence-aware overlapping chunks.
- **Hybrid Search**: Combines semantic vector search (FastEmbed + FAISS `IndexFlatIP`) and keyword search (`BM25Okapi`) using Reciprocal Rank Fusion (`k = 60`).
- **Grounded Answers & Citations**: Answers strictly from retrieved chunks with `[1]`, `[2]` source markers, or replies `"I could not find this in the documents."` when the answer is not present.
- **Document Filter**: Filter search to a single PDF or search across all documents.
- **Quiz Me**: Generates 3 multiple-choice questions from the last retrieved chunks with instant scoring and source page references.
- **Bilingual Output**: Answer in **English** or **Tamil** from English course PDFs.
- **Download Chat**: Export the conversation and its sources as a Markdown file (`docmate_chat.md`).

## Tech Stack
- **Python 3.13**
- **PyMuPDF** (`pymupdf`) — PDF parsing
- **FastEmbed** (`BAAI/bge-small-en-v1.5`) — local embeddings
- **FAISS** (`faiss-cpu`) — vector similarity search (`IndexFlatIP` with L2-normalized vectors)
- **rank-bm25** (`BM25Okapi`) — keyword search
- **Ollama** (`llama3.2:3b`) or **Groq** (`llama-3.1-8b-instant`) — LLM generation
- **Streamlit** — web interface
- **pytest** & **python-dotenv** — testing and configuration

## Setup

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS (Terminal)
```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` to choose your LLM provider:
- For **Ollama** (local): set `LLM_PROVIDER=ollama`, start Ollama (`ollama serve`), and pull the model (`ollama pull llama3.2:3b`).
- For **Groq** (cloud): set `LLM_PROVIDER=groq` and add your `GROQ_API_KEY`.

## Running the App

### Windows
```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

### macOS
```bash
.venv/bin/streamlit run app.py
```

## Running Tests & Evaluation

### Unit Tests (offline, no LLM required)
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### Evaluation
```powershell
.\.venv\Scripts\python.exe -m eval.run_eval
```

## Known Limitations
- **Scanned PDFs**: PDFs that are images without embedded text cannot be read (DocMate prints a warning).
- **Small 3B Local Models**: `llama3.2:3b` may occasionally struggle with strict Tamil grammar or complex multi-part JSON formatting compared to larger models.
- **No OCR / Table Parsing**: Complex multi-column layouts or tables may lose formatting during plain-text extraction.
