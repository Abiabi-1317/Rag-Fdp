# DocMate — Implementation Plan

## Goal
Build **DocMate**, a local RAG (Retrieval-Augmented Generation) web application where students upload course PDFs and ask questions. Answers are grounded strictly in the uploaded PDFs, with file name and page number citations for each fact.

## Fixed Technical Stack
- **Python**: 3.13 in `.venv/`
- **PDF Parsing**: PyMuPDF (`import pymupdf`) — page-by-page extraction
- **Chunking**: Custom chunker (~800 chars, 120 chars overlap, sentence-boundary aware)
- **Embeddings**: FastEmbed (`BAAI/bge-small-en-v1.5`)
- **Vector Store**: FAISS (`faiss-cpu`) `IndexFlatIP` with L2-normalized vectors, persisted in `index/`
- **Keyword Search**: `rank-bm25` (`BM25Okapi`)
- **Hybrid Search**: Reciprocal Rank Fusion (`k = 60`) combining FAISS and BM25 rankings
- **LLM**: Ollama (`ollama`, `llama3.2:3b`) or Groq (`groq`, `llama-3.1-8b-instant`), selected via `LLM_PROVIDER` in `.env`
- **Web UI**: Streamlit
- **Testing & Config**: `pytest`, `python-dotenv`
- **No LangChain or LlamaIndex**

---

## Planned File Structure & Responsibilities

### Root Files
- **`requirements.txt`**: Pinned/listed Python dependencies (`pymupdf`, `fastembed`, `faiss-cpu`, `rank-bm25`, `ollama`, `groq`, `streamlit`, `python-dotenv`, `pytest`).
- **`.env.example`**: Template environment file showing `LLM_PROVIDER` (`ollama` or `groq`), `GROQ_API_KEY`, `OLLAMA_MODEL`, `GROQ_MODEL`, etc.
- **`.gitignore`**: Excludes `.venv/`, `.env`, `index/`, `__pycache__/`, `.pytest_cache/`, and temporary PDFs in `docs/` (if needed).
- **`README.md`**: Setup instructions, environment configuration, how to run the Streamlit app, and how to run tests.
- **`app.py`**: Streamlit web interface for uploading PDFs to `docs/`, triggering indexing, asking questions, and viewing answers with source citations (file name + page number).
  - Main functions: `main()`, `render_sidebar()`, `render_chat()`.

### `rag/` Package
- **`rag/__init__.py`**: Marks `rag` as a Python package and optionally exposes key interfaces.
- **`rag/config.py`**: Loads `.env` via `python-dotenv` and defines project-wide constants (paths for `docs/` and `index/`, chunk size `800`, overlap `120`, RRF `k = 60`, embedding model name, `LLM_PROVIDER`, and model names).
  - Main functions/objects: `Config` dataclass or `get_config()`.
- **`rag/ingest.py`**: Reads PDFs page by page using `pymupdf`, cleans text, and splits it into overlapping chunks at sentence boundaries.
  - Main functions: `extract_pages(pdf_path)`, `chunk_text(text, chunk_size=800, overlap=120)`, `ingest_pdfs(docs_dir)`.
- **`rag/indexer.py`**: Generates L2-normalized embeddings with FastEmbed, builds and saves the FAISS `IndexFlatIP` index, builds and saves the `BM25Okapi` index and chunk metadata to `index/`.
  - Main functions: `build_index(chunks, index_dir)`, `load_index(index_dir)`, `embed_texts(texts)`.
- **`rag/retriever.py`**: Queries both FAISS and BM25, merges results using Reciprocal Rank Fusion (`k = 60`), and returns top-k chunks with metadata (file name, page number, score).
  - Main functions: `reciprocal_rank_fusion(rankings, k=60)`, `retrieve(query, top_k=5)`.
- **`rag/generator.py`**: Formats the prompt with retrieved chunks and strict grounding/citation instructions, and calls either Ollama or Groq based on `LLM_PROVIDER`.
  - Main functions: `build_prompt(query, chunks)`, `generate_answer(query, chunks)`.

### Data, Tests & Evaluation Directories
- **`docs/`**: Folder where uploaded course PDFs are stored.
- **`index/`**: Folder created by the app to persist the FAISS index, BM25 data, and chunk metadata.
- **`tests/`**: `pytest` unit and integration tests for chunking, ingestion, indexing, RRF retrieval, and generation.
- **`eval/`**: Evaluation scripts/datasets for checking retrieval quality and citation accuracy.

---

## Build Order (One File Per Step)

1. **`requirements.txt`** — Define all required Python packages.
2. **`.env.example`** — Define environment variable template.
3. **`.gitignore`** — Ignore `.venv/`, `.env`, `index/`, and cache files.
4. **`rag/__init__.py`** — Initialize the `rag` package.
5. **`rag/config.py`** — Centralize configuration and `.env` loading.
6. **`rag/ingest.py`** — Implement PDF page extraction and sentence-aware chunking.
7. **`rag/indexer.py`** — Implement FastEmbed embedding, FAISS `IndexFlatIP`, and BM25 persistence in `index/`.
8. **`rag/retriever.py`** — Implement hybrid search with Reciprocal Rank Fusion (`k = 60`).
9. **`rag/generator.py`** — Implement prompt building and Ollama/Groq LLM calls.
10. **`app.py`** — Build the Streamlit UI connecting upload, indexing, and Q&A with citations.
11. **`tests/`** — Write `pytest` tests for ingestion, chunking, indexing, and retrieval.
12. **`README.md`** — Document setup, usage, and testing.
