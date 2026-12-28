# PatramIQ 2.0 — The Visual Intelligence Layer for Documents

**Tagline:** *READ DEEPER. RETRIEVE SMARTER. TRUST THE EVIDENCE.*  
**Hackathon:** BharatGen Patram Innovision — Track 2: *Read, Then Retrieve*  
**Core Model:** `bharatgenai/Patram1.5-7B`

---

## Architecture

```text
User
  ↓
Next.js 15 App Router + Three.js 3D UI (web/)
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

## Quick Start (Local)

### 1. Backend (FastAPI)
```powershell
pip install -r backend/requirements.txt
python -m pytest -v
python scripts/run_evaluation.py
uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
```

### 2. Frontend (Next.js + Three.js 3D)
```powershell
cd web
npm install
npm run dev
```
Open **`http://localhost:3000`**.

---

## Deploying on Render (`render.yaml`)

This repository includes a ready-to-use [`render.yaml`](render.yaml) Blueprint that deploys:
1. **`patramiq-api`** (Python Web Service — FastAPI)
2. **`patramiq-web`** (Node Web Service — Next.js 15)

In Render Dashboard:
1. Click **New → Blueprint** and connect `https://github.com/Vankudoth-Sunil-Kumar/PatramIQ`.
2. Update `NEXT_PUBLIC_API_URL` on `patramiq-web` and `ALLOWED_ORIGINS` on `patramiq-api` to match your assigned `*.onrender.com` URLs.
3. For live Patram 1.5 inference, set `PATRAM_MODE=vllm_openai` and `PATRAM_API_BASE_URL` to your remote GPU vLLM endpoint.

## Documentation & Privacy
- **Privacy:** Uses 100% synthetic institutional PDFs (`data/sample_documents/`). Never upload real Aadhaar, PAN, bank, or medical records.
- **Reports:** Fixture sanity-check results are saved to [experiments/fixture_eval_report.json](experiments/fixture_eval_report.json). Live Patram 1.5 results will be written to `experiments/live_eval_report.json` when run with `PATRAM_MODE=vllm_openai` or `huggingface_local`.
- **Docs:** [2-Page Technical Write-Up](docs/TECHNICAL_WRITEUP.md) · [3-Minute Demo Script](docs/DEMO_SCRIPT.md)
