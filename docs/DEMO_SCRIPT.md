# PatramIQ — 3-Minute Hackathon Demo Script

**Track:** Track 2 — *Read, Then Retrieve*  
**Core Model:** `bharatgenai/Patram1.5-7B`

---

## Live Setup Before Recording
1. Terminal 1: `uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend`
2. Terminal 2: `streamlit run frontend/app.py --server.port 8501`
3. Have `data/sample_documents/` ready (`merit_scholarship_2026.pdf`, `merit_scholarship_addendum_2026.pdf`, `hostel_allotment_circular_2026.pdf`, `academic_calendar_2026_27.pdf`).

---

## Timeline (00:00 – 03:00)

- **00:00 – 00:20 | Problem & Vision:**  
  Show the **Welcome** page (`http://localhost:8501`). Explain why plain-text PDF RAG fails on institutional circulars with tables and addenda, and introduce **PatramIQ** powered by BharatGen **Patram 1.5**.
- **00:20 – 00:50 | Upload Synthetic Multi-Page Documents:**  
  Open **Document Library**. Upload the 4 synthetic PDFs (`merit_scholarship_2026.pdf`, `merit_scholarship_addendum_2026.pdf`, `hostel_allotment_circular_2026.pdf`, `academic_calendar_2026_27.pdf`). Point out SHA-256 deduplication and page counts.
- **00:50 – 01:20 | Visual Page Processing:**  
  Open **Document Understanding**. Select `merit_scholarship_2026.pdf` (Page 2). Show the rendered 150 DPI PNG page alongside the extraction provenance badge (`LIVE PATRAM 1.5` when GPU/vLLM is connected, or `OFFLINE FIXTURE` on CPU).
- **01:20 – 01:50 | Structured Text & Atomic Tables:**  
  Click **Tables & Fields** tab to show the extracted 3-tier CGPA & stipend table preserved intact, plus **Raw Patram Output** JSON.
- **01:50 – 02:20 | Evidence-Grounded Q&A & Conflict Detection:**  
  Open **Intelligent Ask**. Ask: *"What is the minimum CGPA and annual income limit for the Merit Scholarship?"* Show the grounded answer, verified page citations, and the **conflict alert** between the original notice (INR 4,50,000) and addendum (INR 6,00,000).
- **02:20 – 02:45 | Explicit Abstention:**  
  Ask an unanswerable question: *"What is the campus electric scooter parking fee?"* Show PatramIQ's explicit abstention (*"I could not find sufficient evidence..."*) with zero fabricated citations.
- **02:45 – 03:00 | Reproducible Evaluation & Honest Limitations:**  
  Open **Evaluation Dashboard** and **Settings & Health**. Show the 32-question Baseline vs Patram comparison, explain that live `bharatgenai/Patram1.5-7B` BF16 inference requires a 20 GB+ GPU / vLLM endpoint, and close.

---

## Backup Plan (If GPU / Internet Is Unavailable)
- Run with `PATRAM_MODE=fixture` (clearly disclosed in the UI sidebar and provenance badges as an offline sanity check) and show `python scripts/run_evaluation.py` output alongside `docs/TECHNICAL_WRITEUP.md`.
