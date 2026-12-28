# PatramIQ — Intelligent Document Knowledge Engine

**Tagline:** *Read Anything. Retrieve Everything. Trust Every Answer.*  
**Hackathon:** BharatGen Patram Innovision — Track 2: *Read, Then Retrieve*  
**Core Model:** `bharatgenai/Patram1.5-7B`

---

## Problem & Solution
Traditional PDF RAG pipelines extract raw text first, breaking tables, losing layout structure, and hallucinating when information is missing. **PatramIQ** renders complex PDFs into page images, extracts structured text, headings, and atomic tables via **BharatGen Patram 1.5**, indexes page-aware chunks with hybrid Dense + BM25 retrieval, and answers questions with verified document/page citations—explicitly abstaining when evidence is insufficient.

## Architecture

```text
User
  ↓
Streamlit UI (frontend/app.py — 8 Pages)
  ↓
FastAPI Backend (backend/app/main.py)
  ↓
Document Ingestion & SHA-256 Deduplication (ingestion_service.py)
  ↓
PyMuPDF Page Rendering — 150 DPI PNG (pdf_service.py)
  ↓
Patram 1.5 Visual Inference (patram_client.py: vllm_openai | huggingface_local | fixture)
  ↓
Page-Aware Chunker & Atomic Table Preservation (chunker.py)
  ↓
Hybrid Retrieval — Dense + BM25Okapi + RRF (retriever.py)
  ↓
Evidence Validation, Conflict Detection & Grounded QA (qa_service.py)
  ↓
Page-Level Citations / Explicit Abstention
```

## Quick Start

```bash
cp .env.example .env
pip install -r backend/requirements.txt

# 1. Run regression & unit tests (16 tests)
python -m pytest -v

# 2. Generate 4 synthetic sample PDFs
python scripts/generate_sample_pdfs.py

# 3. Run reproducible 32-question evaluation
python scripts/run_evaluation.py

# 4. Launch Backend & Frontend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
streamlit run frontend/app.py --server.port 8501
```

## Docker Deployment
CPU-only Docker runs the API, UI, and `fixture` mode. Live `bharatgenai/Patram1.5-7B` BF16 inference requires a 20 GB+ CUDA GPU (`--gpus all`) or a remote `PATRAM_API_BASE_URL` vLLM endpoint.

```bash
docker compose up --build
```

## Evaluation & Privacy
- **Privacy:** Uses 100% synthetic institutional PDFs (`data/sample_documents/`). Never upload real Aadhaar, PAN, bank, or medical records.
- **Reports:** Fixture sanity-check results are saved to [experiments/fixture_eval_report.json](experiments/fixture_eval_report.json). Live Patram 1.5 results will be written to `experiments/live_eval_report.json` when run with `PATRAM_MODE=vllm_openai` or `huggingface_local`.
- **Docs:** [2-Page Technical Write-Up](docs/TECHNICAL_WRITEUP.md) · [3-Minute Demo Script](docs/DEMO_SCRIPT.md)
