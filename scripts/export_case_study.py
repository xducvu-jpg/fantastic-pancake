#!/usr/bin/env python3
"""Xuất case study thành labs_chuyen_de/chXX_<ten>/. Thiếu một điều kiện thì từ chối."""
import argparse, re, shutil, sys, tempfile
from pathlib import Path
import yaml
import check_project as cp

CASE = "reports/case_study"


def consent_rows(root):
    rows = {}
    for line in cp.table_rows(cp.read(root / CASE / "CONSENT.md")):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 6:
            rows[c[0]] = dict(agree=c[1], credit=c[2], name=c[3], date=c[4], record=c[5])
    return rows


def load(root, rel):
    return yaml.safe_load(cp.read(root / rel)) or {}


def gate(root, trial=False, offline=False):
    """Trả về danh sách lý do từ chối."""
    errors = []
    meta, project = load(root, f"{CASE}/metadata.yml"), load(root, "project.yml")
    if not re.fullmatch(r"[a-z0-9_]+", str(meta.get("slug") or "")):
        errors.append("metadata.yml: slug chỉ gồm chữ thường không dấu, số, gạch dưới")
    if meta.get("chapter") not in range(1, 14):
        errors.append("metadata.yml: chapter phải từ 1 đến 13")
    for k in ("title", "clo", "methods", "difficulty", "duration_minutes"):
        if not meta.get(k):
            errors.append(f"metadata.yml: thiếu {k}")
    study = cp.read(root / CASE / "CASE_STUDY.md")
    if not study or "[ĐIỀN CASE:" in study:
        errors.append("CASE_STUDY.md chưa điền xong")

    rows = consent_rows(root)
    members = [str(m.get("id", "")) for m in project.get("members") or []]
    if not members:
        errors.append("đồng ý: project.yml không có thành viên")
    for m in members:
        r = rows.get(m)
        if not r or r["agree"].lower() != "có" or not r["date"] or not r["record"]:
            errors.append(f"đồng ý: {m} chưa đồng ý đầy đủ (Có, ngày, nơi lưu bản ký)")
        elif r["credit"].lower() not in ("tên", "ẩn danh") or (r["credit"].lower() == "tên" and not r["name"]):
            errors.append(f"đồng ý: {m} chưa chọn cách ghi công hợp lệ")

    datasets = load(root, "data/manifest.yml").get("datasets") or []
    listed = {d.get("file"): d for d in datasets}
    files = [p.relative_to(root).as_posix() for p in (root / "data/processed").rglob("*") if p.is_file() and p.name != ".gitkeep"]
    if not files:
        errors.append("dữ liệu: data/processed/ trống")
    for f in files:
        d = listed.get(f)
        if not d or d.get("redistributable") is not True or not d.get("license"):
            errors.append(f"dữ liệu: {f} chưa có giấy phép cho phép phân phối lại")

    for name, status, notes in cp.run_checks(root, "M4", offline=offline):
        if status != cp.OK:
            errors.append(f"make check: [{status}] {name}: {'; '.join(notes[:3])}")

    approval = meta.get("approval") or {}
    if trial:
        if not datasets or any(d.get("synthetic") is not True for d in datasets):
            errors.append("bản thử chỉ dùng cho dữ liệu tổng hợp")
    elif not (approval.get("instructor") and approval.get("date")):
        errors.append("giảng viên chưa duyệt (approval.instructor, approval.date)")
    return errors


def export(root, out_dir, trial=False, offline=False):
    errors = gate(root, trial, offline)
    if errors:
        return None, errors
    meta, rows = load(root, f"{CASE}/metadata.yml"), consent_rows(root)
    name = f"ch{meta['chapter']:02d}_{meta['slug']}"
    final = Path(out_dir).resolve() / name
    if final.exists():
        return None, [f"{final} đã tồn tại; xoá hoặc đổi tên trước khi xuất"]
    credited = [r["name"] for r in rows.values() if r["credit"].lower() == "tên"]
    hidden = [r["name"] for r in rows.values() if r["credit"].lower() != "tên" and r["name"]]
    hidden += [str(m["github"]) for m in load(root, "project.yml").get("members") or [] if m.get("github")]

    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / name
        ignore = shutil.ignore_patterns(".gitkeep", "__pycache__", ".ipynb_checkpoints", ".DS_Store")
        for src, to in [("data/processed", "data/processed"), ("data/scripts", "data/scripts"), ("src", "src"),
                        ("notebooks", "notebooks"), ("reports/figures", "figures")]:
            (dst / to).parent.mkdir(parents=True, exist_ok=True)
            if (root / src).is_dir():
                shutil.copytree(root / src, dst / to, ignore=ignore)
            else:
                (dst / to).mkdir()
        (dst / "report").mkdir()
        shutil.copy(root / "reports/final_report.md", dst / "report/final_report.md")
        for f in ("data/manifest.yml", "data/data_dictionary.csv", "requirements.txt"):
            shutil.copy(root / f, dst / f)
        import nbformat
        for p in (dst / "notebooks").glob("*.ipynb"):
            nb = nbformat.read(p, as_version=4)
            for c in nb.cells:
                if c.cell_type == "code":
                    c.outputs, c.execution_count = [], None
                c.metadata = {}
            nbformat.write(nb, p)
        head = ""
        if trial:
            head = "> **BẢN THỬ — dữ liệu tổng hợp, chưa được giảng viên duyệt, không dùng để xuất bản.**\n\n"
        else:
            a = meta["approval"]
            head = f"> Giảng viên duyệt: {a['instructor']}, ngày {a['date']}.\n\n"
        tail = f"\n\n## Thông tin\n\n- Chương: {meta['chapter']}\n- Chuẩn đầu ra: {', '.join(map(str, meta['clo']))}\n" \
               f"- Phương pháp: {', '.join(meta['methods'])}\n- Độ khó: {meta['difficulty']}\n- Thời lượng: {meta['duration_minutes']} phút\n" \
               f"- Tác giả: {', '.join(credited) if credited else 'Nhóm sinh viên (ẩn danh)'}\n"
        (dst / "README.md").write_text(head + cp.read(root / CASE / "CASE_STUDY.md").rstrip() + tail, encoding="utf-8")

        leaks = []
        for p in dst.rglob("*"):
            if not p.is_file():
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            rel = p.relative_to(dst).as_posix()
            leaks += [f"{rel}: còn tên hoặc tài khoản không được công bố" for h in hidden if h.lower() in text.lower()]
            leaks += [f"{rel}:{line}: nghi có {kind}" for kind, line in cp.scan_text(text)]
        if leaks:
            return None, leaks
        status, notes = cp.check_notebooks(dst, "M4")
        if status != cp.OK:
            return None, [f"gói xuất không chạy lại được: {'; '.join(notes)}"]
        final.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(dst, final)
    return final, []


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="export/labs_chuyen_de")
    ap.add_argument("--trial", action="store_true", help="bản thử, chỉ cho dữ liệu tổng hợp")
    a = ap.parse_args()
    path, errors = export(Path(a.root).resolve(), a.out, a.trial)
    if errors:
        print("TỪ CHỐI XUẤT:")
        for e in errors:
            print(" -", e)
        return 1
    print("Đã xuất:", path)
    print("Đưa vào repo sách bằng một PR riêng, làm thủ công. Ảnh và tệp nhị phân phải được người duyệt xem lại.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
