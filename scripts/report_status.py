#!/usr/bin/env python3
"""Sinh reports/progress/STATUS.md."""
import csv, datetime, json, subprocess
from pathlib import Path
from check_project import FILES, LEVEL, PLACEHOLDER, current_milestone, read

root = Path(__file__).resolve().parents[1]
ms = current_milestone(root)
out = [f"# Trạng thái dự án", "", f"Sinh ngày {datetime.date.today()}. Mốc hiện tại: **{ms}**.", "",
       "## Trường phải điền đến mốc hiện tại", "", "| Tệp | Còn lại |", "|---|---|"]
total = 0
for f in FILES:
    n = sum(1 for m in PLACEHOLDER.findall(read(root / f)) if LEVEL[m] <= LEVEL[ms])
    total += n
    if n:
        out.append(f"| {f} | {n} |")
out.append(f"| **Tổng** | {total} |")
with open(root / "claims/claim_register.csv", newline="", encoding="utf-8-sig") as fh:
    out += ["", "## Sổ tuyên bố", "", f"Số tuyên bố: {len(list(csv.DictReader(fh)))}"]
for kind, label in (("issue", "Issue đang mở"), ("pr", "PR đang mở")):
    out += ["", f"## {label}", ""]
    try:
        r = subprocess.run(["gh", kind, "list", "--limit", "100", "--json", "number,title"], cwd=root, capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise RuntimeError
        items = json.loads(r.stdout)
        out += [f"- #{i['number']} {i['title']}" for i in items] or ["Không có."]
    except Exception:
        out.append("CHƯA KIỂM TRA (không gọi được gh).")
(root / "reports/progress/STATUS.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("Đã ghi reports/progress/STATUS.md")
