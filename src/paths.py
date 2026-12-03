"""Đường dẫn dùng chung, chạy được cả trong repo dự án lẫn trong gói case study đã xuất."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORTED = (ROOT / "report").is_dir()
REPORT = ROOT / ("report" if EXPORTED else "reports")
FIGURES = ROOT / "figures" if EXPORTED else ROOT / "reports" / "figures"
