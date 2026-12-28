# PatramIQ — Intelligent Document Knowledge Engine

**Tagline:** *Read Anything. Retrieve Everything. Trust Every Answer.*  
**Hackathon:** BharatGen Patram Innovision — Track 2: *Read, Then Retrieve*  
**Core Model:** `bharatgenai/Patram1.5-7B`

---

## Architecture

```text
PDF Upload (SHA-256 Dedup)
  -> PyMuPDF Page Rendering (150 DPI PNG)
  -> Patram 1.5 Vision-Language Extraction (vllm_openai | huggingface_local | fixture)
  -> Page-Aware Chunker (Atomic Tables + Structured Fields + Provenance)
  -> Hybrid Retriever (Dense + BM25Okapi + Saturating Norm + RRF)
  -> Grounded QA Engine (Verified Citations + Conflict Detection + Abstention)
```

## Quick Start (Local)

```bash
cp .env.example .env
pip install -r backend/requirements.txt

# 1. Run all unit & integration tests
python -m pytest -v

# 2. Run the 32-question reproducible evaluation (prints Baseline vs Patram 1.5)
python scripts/run_evaluation.py

# 3. Generate 4 synthetic sample PDFs for demo uploads
python scripts/generate_sample_pdfs.py

# 4. Start FastAPI backend (Terminal 1)
uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend

# 5. Start 3D-effect 8-page Streamlit UI (Terminal 2)
streamlit run frontend/app.py --server.port 8501
```

## Docker Compose

```bash
docker compose up --build
```

- Backend API: `http://localhost:8000/docs`
- Frontend UI: `http://localhost:8501`

## Patram 1.5 Inference Modes

Set `PATRAM_MODE` in `.env`:
- `vllm_openai`: Connects to a live vLLM server serving `bharatgenai/Patram1.5-7B` (`PATRAM_API_BASE_URL`).
- `huggingface_local`: Runs `bharatgenai/Patram1.5-7B` locally on a 20 GB+ CUDA GPU with `HF_TOKEN`.
- `fixture`: Clearly labelled offline test fixture (`is_simulated=True`) for CPU-only development and CI.

## Documentation
- [2-Page Technical Write-Up](docs/TECHNICAL_WRITEUP.md)
- [Latest Evaluation Report](experiments/latest_eval_report.json)
