"""Design system CSS with 3D perspective depth for PatramIQ."""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --bg-primary: #0B1120;
  --bg-secondary: #111827;
  --bg-card: #172235;
  --accent-primary: #5B8CFF;
  --accent-secondary: #22C7B8;
  --text-primary: #F8FAFC;
  --text-secondary: #94A3B8;
  --border-color: #263449;
}

html, body, [class*="css"], .stApp {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  background-color: var(--bg-primary) !important;
  color: var(--text-primary) !important;
}

[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0D1528 0%, #111827 100%) !important;
  border-right: 1px solid var(--border-color) !important;
}

/* 3D Perspective Container & Interactive Cards */
.patram-stage {
  perspective: 1200px;
}

.patram-card-3d {
  background: linear-gradient(145deg, rgba(23, 34, 53, 0.96), rgba(17, 24, 39, 0.98));
  border: 1px solid var(--border-color);
  border-radius: 14px;
  padding: 20px 22px;
  box-shadow:
    0 14px 35px rgba(2, 6, 23, 0.55),
    inset 0 1px 0 rgba(255, 255, 255, 0.06);
  transform-style: preserve-3d;
  transition: transform 0.32s cubic-bezier(0.22, 1, 0.36, 1),
              border-color 0.25s ease,
              box-shadow 0.32s ease;
  margin-bottom: 14px;
}

.patram-card-3d:hover {
  transform: translateY(-4px) rotateX(2.5deg) rotateY(-2deg);
  border-color: rgba(91, 140, 255, 0.65);
  box-shadow:
    0 22px 48px rgba(91, 140, 255, 0.16),
    0 8px 20px rgba(34, 199, 184, 0.10),
    inset 0 1px 0 rgba(255, 255, 255, 0.12);
}

.patram-hero-3d {
  background: radial-gradient(circle at 15% 15%, rgba(91, 140, 255, 0.16), transparent 45%),
              radial-gradient(circle at 85% 80%, rgba(34, 199, 184, 0.14), transparent 45%),
              linear-gradient(145deg, #131D33 0%, #0E1629 100%);
  border: 1px solid rgba(91, 140, 255, 0.32);
  border-radius: 18px;
  padding: 34px 36px;
  box-shadow:
    0 24px 60px rgba(2, 6, 23, 0.72),
    inset 0 1px 0 rgba(255, 255, 255, 0.08);
  transform: perspective(1400px) rotateX(1deg);
  transition: transform 0.4s ease;
  margin-bottom: 22px;
}

.patram-hero-3d:hover {
  transform: perspective(1400px) rotateX(0deg) translateY(-2px);
}

.patram-badge {
  display: inline-block;
  padding: 4px 11px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.02em;
  border: 1px solid rgba(91, 140, 255, 0.4);
  background: rgba(91, 140, 255, 0.12);
  color: #93B4FF;
  margin-right: 6px;
}

.patram-badge-teal {
  border-color: rgba(34, 199, 184, 0.45);
  background: rgba(34, 199, 184, 0.12);
  color: #5CE1D4;
}

.patram-badge-warn {
  border-color: rgba(245, 158, 11, 0.45);
  background: rgba(245, 158, 11, 0.14);
  color: #FCD34D;
}

.patram-kpi-val {
  font-size: 28px;
  font-weight: 800;
  color: var(--text-primary);
  line-height: 1.15;
}

.patram-kpi-lbl {
  font-size: 12.5px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-bottom: 6px;
}

.patram-pipeline-node {
  background: rgba(17, 24, 39, 0.92);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 12px 14px;
  text-align: center;
  box-shadow: 0 10px 24px rgba(2, 6, 23, 0.45);
  transition: transform 0.25s ease, border-color 0.25s ease;
}

.patram-pipeline-node:hover {
  transform: translateY(-3px) scale(1.02);
  border-color: var(--accent-secondary);
}

.stButton > button {
  border-radius: 10px !important;
  border: 1px solid rgba(91, 140, 255, 0.45) !important;
  background: linear-gradient(135deg, #3B6EF5 0%, #5B8CFF 100%) !important;
  color: #F8FAFC !important;
  font-weight: 600 !important;
  transition: transform 0.18s ease, box-shadow 0.18s ease !important;
}

.stButton > button:hover {
  transform: translateY(-1px) !important;
  box-shadow: 0 8px 20px rgba(91, 140, 255, 0.35) !important;
}
</style>
"""
