"""PatramIQ — Intelligent Document Knowledge Engine (8-Page 3D SaaS Frontend)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from api_client import (
    API_BASE_URL,
    api_delete,
    api_get,
    api_post,
    api_upload_pdf,
    page_image_url,
)
from styles import CUSTOM_CSS

st.set_page_config(
    page_title="PatramIQ — Intelligent Document Knowledge Engine",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

PAGES = [
    "Welcome",
    "Dashboard",
    "Document Library",
    "Document Understanding",
    "Intelligent Ask",
    "Cross-Document Comparison",
    "Evaluation Dashboard",
    "Settings & Health",
]

if "nav_page" not in st.session_state:
    st.session_state.nav_page = "Welcome"


def _safe_health() -> dict | None:
    try:
        return api_get("/api/v1/health")
    except Exception:
        return None


with st.sidebar:
    st.markdown(
        """
        <div style="padding: 8px 4px 16px 4px;">
          <div style="font-size:22px;font-weight:800;letter-spacing:-0.02em;color:#F8FAFC;">
            Patram<span style="color:#5B8CFF;">IQ</span>
          </div>
          <div style="font-size:12px;color:#94A3B8;">
            Intelligent Document Knowledge Engine
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    selected = st.radio(
        "Navigation",
        PAGES,
        index=PAGES.index(st.session_state.nav_page),
        label_visibility="collapsed",
    )
    st.session_state.nav_page = selected

    st.markdown("---")
    health = _safe_health()
    if health is None:
        st.error(f"Backend offline ({API_BASE_URL})")
    else:
        patram = health.get("patram", {})
        mode = patram.get("provider_mode", "unknown")
        if patram.get("is_live_patram"):
            st.success(f"Patram 1.5 Live ({mode})")
        else:
            st.warning(f"Patram Mode: {mode.upper()} (Simulated)")


def render_welcome() -> None:
    st.markdown(
        """
        <div class="patram-hero-3d">
          <span class="patram-badge">BharatGen Patram Innovision</span>
          <span class="patram-badge patram-badge-teal">Track 2 · Read, Then Retrieve</span>
          <h1 style="font-size:36px;font-weight:800;margin:14px 0 8px 0;letter-spacing:-0.03em;">
            PatramIQ — Read Anything. Retrieve Everything. Trust Every Answer.
          </h1>
          <p style="font-size:15.5px;color:#94A3B8;max-width:780px;line-height:1.6;">
            An evidence-grounded document intelligence platform powered by <strong>BharatGen Patram 1.5</strong>.
            PatramIQ renders complex PDFs to page images, extracts layout-aware text and atomic tables,
            indexes page-level chunks with hybrid Dense + BM25 search, and abstains whenever evidence is insufficient.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns([1.2, 1, 2])
    with c1:
        if st.button("Open Ask Workspace →", use_container_width=True):
            st.session_state.nav_page = "Intelligent Ask"
            st.rerun()
    with c2:
        if st.button("Upload Documents", use_container_width=True):
            st.session_state.nav_page = "Document Library"
            st.rerun()

    st.markdown("### End-to-End Document Intelligence Pipeline")
    steps = [
        ("1. Page Render", "PyMuPDF 150 DPI PNGs"),
        ("2. Patram 1.5", "Direct VLM Page Reading"),
        ("3. Atomic Chunks", "Tables & Headings Intact"),
        ("4. Hybrid Index", "Dense + BM25 + RRF"),
        ("5. Grounded QA", "Citations & Abstention"),
    ]
    cols = st.columns(5)
    for col, (title, desc) in zip(cols, steps):
        with col:
            st.markdown(
                f"""
                <div class="patram-pipeline-node">
                  <div style="font-weight:700;color:#5B8CFF;font-size:14px;">{title}</div>
                  <div style="font-size:12px;color:#94A3B8;margin-top:4px;">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("### Core Capabilities")
    f1, f2, f3 = st.columns(3)
    features = [
        (
            "Vision-First Reading",
            "Patram 1.5 reads rendered page images directly without brittle legacy OCR pipelines, preserving tables and structured fields.",
        ),
        (
            "Zero-Hallucination Grounding",
            "Every claim carries verified document + page citations. Unanswerable queries trigger explicit abstention instead of guesses.",
        ),
        (
            "Reproducible Evaluation",
            "32-question benchmark comparing plain-text baseline vs Patram 1.5 across Recall@K, MRR, Citation & Abstention Accuracy.",
        ),
    ]
    for col, (title, body) in zip((f1, f2, f3), features):
        with col:
            st.markdown(
                f"""
                <div class="patram-stage">
                  <div class="patram-card-3d">
                    <div style="font-weight:700;font-size:16px;color:#F8FAFC;margin-bottom:6px;">{title}</div>
                    <div style="font-size:13.5px;color:#94A3B8;line-height:1.55;">{body}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_dashboard() -> None:
    st.markdown("## Main Dashboard")
    try:
        stats = api_get("/api/v1/dashboard/stats")
    except Exception as exc:
        st.error(f"Could not load dashboard stats: {exc}")
        return

    kpis = [
        ("Uploaded Documents", stats["total_documents"]),
        ("Indexed Documents", stats["indexed_documents"]),
        ("Processed Pages", stats["total_pages"]),
        ("Indexed Chunks", stats["total_chunks"]),
        ("Failed Jobs", stats["failed_documents"]),
    ]
    cols = st.columns(5)
    for col, (label, val) in zip(cols, kpis):
        with col:
            st.markdown(
                f"""
                <div class="patram-card-3d">
                  <div class="patram-kpi-lbl">{label}</div>
                  <div class="patram-kpi-val">{val}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    left, right = st.columns(2)
    with left:
        st.markdown("### Recent Documents")
        if not stats["recent_documents"]:
            st.info("No documents uploaded yet. Go to Document Library to upload PDFs.")
        else:
            st.dataframe(pd.DataFrame(stats["recent_documents"]), use_container_width=True, hide_index=True)

    with right:
        st.markdown("### Recent Question History")
        if not stats["recent_queries"]:
            st.info("No questions asked yet. Open Intelligent Ask to query your documents.")
        else:
            st.dataframe(pd.DataFrame(stats["recent_queries"]), use_container_width=True, hide_index=True)


def render_library() -> None:
    st.markdown("## Document Library")
    with st.expander("Upload PDF Documents", expanded=True):
        collection = st.text_input("Collection Tag", value="default")
        uploaded_files = st.file_uploader(
            "Drag and drop one or more PDF files",
            type=["pdf"],
            accept_multiple_files=True,
        )
        if uploaded_files and st.button("Process & Index Uploaded PDFs"):
            progress = st.progress(0)
            for idx, uf in enumerate(uploaded_files, start=1):
                try:
                    res = api_upload_pdf(uf.name, uf.read(), collection)
                    if res["is_duplicate"]:
                        st.warning(f"Duplicate skipped: {uf.name} ({res['message']})")
                    else:
                        st.success(f"Indexed {uf.name} ({res['document']['page_count']} pages)")
                except Exception as exc:
                    st.error(f"Failed to upload {uf.name}: {exc}")
                progress.progress(idx / len(uploaded_files))

    try:
        docs = api_get("/api/v1/documents")
    except Exception as exc:
        st.error(f"Failed to load documents: {exc}")
        return

    search_q = st.text_input("Filter documents by filename or collection", "")
    filtered = [
        d
        for d in docs
        if not search_q.strip()
        or search_q.lower() in d["original_filename"].lower()
        or search_q.lower() in d["collection"].lower()
    ]

    if not filtered:
        st.info("No matching documents found.")
        return

    for doc in filtered:
        with st.container():
            c1, c2, c3, c4 = st.columns([3, 1.5, 1, 1.4])
            c1.markdown(
                f"**{doc['original_filename']}**  \n"
                f"<span style='color:#94A3B8;font-size:12px;'>Collection: {doc['collection']} · "
                f"{doc['page_count']} page(s) · {doc['file_size_bytes']:,} bytes</span>",
                unsafe_allow_html=True,
            )
            c2.markdown(f"Status: `{doc['status']}`")
            if c3.button("Reprocess", key=f"re_{doc['id']}"):
                api_post(f"/api/v1/documents/{doc['id']}/reprocess")
                st.rerun()
            if c4.button("Delete", key=f"del_{doc['id']}"):
                api_delete(f"/api/v1/documents/{doc['id']}")
                st.rerun()
            st.markdown("---")


def render_understanding() -> None:
    st.markdown("## Document Understanding Workspace")
    try:
        docs = api_get("/api/v1/documents")
    except Exception as exc:
        st.error(f"Could not fetch documents: {exc}")
        return
    if not docs:
        st.info("Upload a PDF in Document Library first to inspect page-level Patram extractions.")
        return

    doc_map = {f"{d['original_filename']} ({d['page_count']}p)": d["id"] for d in docs}
    selected_label = st.selectbox("Select Document", list(doc_map.keys()))
    detail = api_get(f"/api/v1/documents/{doc_map[selected_label]}")

    pages = detail.get("pages", [])
    if not pages:
        st.warning("No rendered pages available for this document.")
        return

    page_num = st.slider("Page Number", 1, len(pages), 1)
    page = pages[page_num - 1]

    provenance = "OFFLINE FIXTURE (Simulated)" if page["is_simulated"] else f"LIVE PATRAM 1.5 ({page['provider_mode']})"
    badge_cls = "patram-badge-warn" if page["is_simulated"] else "patram-badge-teal"
    st.markdown(
        f'<span class="patram-badge {badge_cls}">{provenance}</span> '
        f'<span class="patram-badge">Status: {page["extraction_status"]}</span> '
        f'<span class="patram-badge">Latency: {page["latency_ms"]:.1f} ms</span>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1, 1.2])
    with left:
        st.markdown("### Rendered Page Image")
        st.image(page_image_url(detail["id"], page_num), use_container_width=True)

    with right:
        t1, t2, t3, t4 = st.tabs(["Extracted Text", "Tables & Fields", "Raw Patram Output", "Logs"])
        with t1:
            if page["headings"]:
                st.markdown("**Headings:** " + " · ".join(page["headings"]))
            st.text_area("Reading-Order Text", value=page["extracted_text"], height=320)
        with t2:
            if page["tables"]:
                for tbl in page["tables"]:
                    st.markdown(f"**{tbl.get('title') or 'Extracted Table'}**")
                    if tbl.get("headers") and tbl.get("rows"):
                        st.dataframe(pd.DataFrame(tbl["rows"], columns=tbl["headers"]), use_container_width=True)
                    elif tbl.get("markdown"):
                        st.markdown(tbl["markdown"])
            else:
                st.info("No tables extracted on this page.")
            if page["structured_fields"]:
                st.markdown("**Structured Fields**")
                st.json(page["structured_fields"])
        with t3:
            st.code(page["raw_output"] or "", language="json")
        with t4:
            st.dataframe(pd.DataFrame(detail.get("logs", [])), use_container_width=True, hide_index=True)


def render_ask() -> None:
    st.markdown("## Intelligent Ask Workspace")
    try:
        docs = api_get("/api/v1/documents")
    except Exception as exc:
        st.error(f"Could not connect to backend: {exc}")
        return

    collections = sorted({d["collection"] for d in docs})
    st.caption(
        "Try asking: *\"What is the minimum CGPA and income limit?\"* · "
        "*\"What tuition waiver applies to 9.2 CGPA?\"* · "
        "*\"What is the campus electric scooter parking fee?\"* (unanswerable abstention test)"
    )
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        question = st.text_input(
            "Ask a question across your documents",
            placeholder="e.g., What were the eligibility requirements mentioned in the scholarship notices?",
        )
    with c2:
        col_filter = st.selectbox("Collection Filter", ["All"] + collections)
    with c3:
        top_k = st.number_input("Top-K Chunks", min_value=1, max_value=15, value=5)

    if st.button("Ask PatramIQ", use_container_width=False) and question.strip():
        payload = {
            "question": question.strip(),
            "collection": None if col_filter == "All" else col_filter,
            "top_k": int(top_k),
        }
        with st.spinner("Retrieving evidence & verifying citations..."):
            res = api_post("/api/v1/ask", payload)

        if res["abstained"]:
            st.warning(f"**Abstained (Insufficient Evidence):** {res['answer']}")
            st.caption(res.get("abstention_reason", ""))
        else:
            if res["has_conflicts"]:
                st.error("⚠️ Conflicting statements/figures detected across retrieved sources.")
            st.markdown(
                f"""
                <div class="patram-card-3d">
                  <span class="patram-badge patram-badge-teal">Evidence: {res['evidence_sufficiency'].upper()}</span>
                  <span class="patram-badge">Confidence: {res['confidence']:.2f}</span>
                  <span class="patram-badge">Latency: {res['total_latency_ms']:.1f} ms</span>
                  <div style="margin-top:12px;font-size:15px;line-height:1.65;white-space:pre-line;">{res['answer']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if res["citations"]:
            st.markdown("### Source Evidence & Citations")
            for cit in res["citations"]:
                sim_note = " · [Fixture]" if cit["is_simulated"] else ""
                with st.expander(
                    f"{cit['document_name']} — Page {cit['page_number']} (Score: {cit['hybrid_score']:.3f}{sim_note})"
                ):
                    if cit["section_heading"]:
                        st.markdown(f"**Section:** {cit['section_heading']}")
                    st.write(cit["excerpt"])

    st.markdown("### Recent Conversation History")
    try:
        history = api_get("/api/v1/ask/history", {"limit": 10})
        if history:
            for item in history:
                status_lbl = "ABSTAINED" if item["abstained"] else f"CONF {item['confidence']:.2f}"
                with st.expander(f"[{status_lbl}] {item['question']}"):
                    st.write(item["answer"])
        else:
            st.info("No questions asked yet.")
    except Exception:
        pass


def render_compare() -> None:
    st.markdown("## Cross-Document Comparison")
    try:
        docs = api_get("/api/v1/documents")
    except Exception as exc:
        st.error(f"Could not fetch documents: {exc}")
        return
    if len(docs) < 2:
        st.info("Upload at least 2 documents in Document Library to run cross-document comparison.")
        return

    doc_map = {f"{d['original_filename']} ({d['collection']})": d["id"] for d in docs}
    selected = st.multiselect("Select 2 or more documents to compare", list(doc_map.keys()))
    topic = st.text_input("Comparison Topic", placeholder="e.g., scholarship income limit and deadline")

    if st.button("Compare Selected Documents") and len(selected) >= 2 and topic.strip():
        res = api_post(
            "/api/v1/compare",
            {"topic": topic.strip(), "document_ids": [doc_map[s] for s in selected]},
        )
        if res["conflict_detected"]:
            st.error(f"⚠️ Conflict Detected: {res['conflict_summary']}")
        else:
            st.success(res["conflict_summary"])
        if res["repeated_terms"]:
            st.caption("Shared key terms: " + ", ".join(res["repeated_terms"]))
        if res["rows"]:
            st.dataframe(pd.DataFrame(res["rows"]), use_container_width=True, hide_index=True)


def render_evaluation() -> None:
    st.markdown("## Evaluation Dashboard")
    st.caption(
        "Compares Plain-Text Baseline vs Patram 1.5 pipeline on the fixed 32-question benchmark (`patramiq-synth-v1.0`)."
    )
    if st.button("Run Reproducible Benchmark Comparison"):
        with st.spinner("Running 32-question evaluation..."):
            report = api_post("/api/v1/evaluation/run")
        st.success(f"Completed evaluation on {report['dataset_version']} (Simulated={report['is_simulated_patram']})")

    try:
        runs = api_get("/api/v1/evaluation/runs", {"limit": 10})
    except Exception as exc:
        st.error(f"Could not load evaluation runs: {exc}")
        return

    if not runs:
        st.info("No evaluation runs recorded yet. Click the button above to run the benchmark.")
        return

    latest_two = runs[:2]
    rows = []
    for r in latest_two:
        m = r["metrics"]
        rows.append({"Pipeline": r["pipeline_name"], **m})
    df = pd.DataFrame(rows)
    st.markdown("### Latest Baseline vs Patram 1.5 Comparison")
    st.dataframe(df, use_container_width=True, hide_index=True)

    metric_cols = ["recall_at_k", "mrr", "answer_accuracy", "citation_correctness", "abstention_accuracy"]
    if all(c in df.columns for c in metric_cols):
        chart_df = df.set_index("Pipeline")[metric_cols].T
        st.bar_chart(chart_df)

    st.markdown("### Experiment History")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Run ID": r["id"][:8],
                    "Dataset": r["dataset_version"],
                    "Pipeline": r["pipeline_name"],
                    "Recall@K": r["metrics"].get("recall_at_k"),
                    "Answer Acc": r["metrics"].get("answer_accuracy"),
                    "Abstention Acc": r["metrics"].get("abstention_accuracy"),
                    "Created": r["created_at"],
                }
                for r in runs
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )


def render_settings() -> None:
    st.markdown("## Settings & System Health")
    health = _safe_health()
    if health is None:
        st.error("FastAPI backend is unreachable.")
        return

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Patram 1.5 Connectivity")
        st.json(health.get("patram", {}))
    with c2:
        st.markdown("### Hardware, Database & Public Config")
        st.json(
            {
                "hardware": health.get("hardware", {}),
                "database": health.get("database", {}),
                "config": health.get("config", {}),
            }
        )


ROUTER = {
    "Welcome": render_welcome,
    "Dashboard": render_dashboard,
    "Document Library": render_library,
    "Document Understanding": render_understanding,
    "Intelligent Ask": render_ask,
    "Cross-Document Comparison": render_compare,
    "Evaluation Dashboard": render_evaluation,
    "Settings & Health": render_settings,
}
ROUTER[st.session_state.nav_page]()
