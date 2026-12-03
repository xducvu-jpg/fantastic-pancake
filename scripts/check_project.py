#!/usr/bin/env python3
"""Kiểm tra dự án theo mốc. Mỗi mục: ĐẠT, LỖI hoặc CHƯA KIỂM TRA."""
import argparse, csv, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request
from pathlib import Path

OK, FAIL, SKIP = "ĐẠT", "LỖI", "CHƯA KIỂM TRA"
LEVEL = {"M1": 1, "M2": 2, "M3": 3, "M4": 4}
DIRS = ["docs", "data", "notebooks", "prompts", "claims", "reports", "releases"]
DOCS = ["01_CLINICAL_QUESTION_TEMPLATE", "02_DATA_AUDIT_TEMPLATE", "03_LITERATURE_REVIEW_TEMPLATE",
        "04_REPRODUCIBILITY_PLAN_TEMPLATE", "05_STATISTICAL_ANALYSIS_PLAN", "06_MODEL_EVALUATION_TEMPLATE",
        "07_ETHICAL_REVIEW_TEMPLATE", "08_PROJECT_REFLECTION_TEMPLATE", "AI_USAGE_DECLARATION"]
FILES = ["README.md", "project.yml", "claims/claim_register.csv", "prompts/PROMPT_LOG.md",
         "data/data_dictionary.csv", "data/manifest.yml", "reports/final_report.md"] + [f"docs/{d}.md" for d in DOCS]
PLACEHOLDER = re.compile(r"\[ĐIỀN (M[1-4]):")
NO_AI = "Không sử dụng công cụ AI tạo sinh"
SECRETS = {
    "khoá riêng": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "khoá AWS": r"\bAKIA[0-9A-Z]{16}\b",
    "token GitHub": r"\bgh[pousr]_[A-Za-z0-9]{30,}\b",
    "khoá API": r"\bsk-[A-Za-z0-9_-]{24,}\b",
    "email": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "số điện thoại": r"(?<![\w./-])(?:\+84|0)\d{9}(?![\w./-])",
    "số định danh 12 chữ số": r"(?<![\w./-])\d{12}(?![\w./-])",
}
ALLOWED_EMAIL = re.compile(r"^noreply@|^git@github\.com$|@users\.noreply\.github\.com$|@example\.(com|org)$")
MAX_BYTES = 5 * 1024 * 1024


def read(p):
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def result(errors, ok_note=""):
    return (FAIL, errors) if errors else (OK, [ok_note] if ok_note else [])


def check_structure(root, ms):
    errors = [f"thiếu thư mục {d}/" for d in DIRS if not (root / d).is_dir()]
    errors += [f"thiếu tệp {f}" for f in FILES if not (root / f).is_file()]
    targets = [root / f for f in FILES] + [root / f"reports/progress/{m}.md" for m in LEVEL if LEVEL[m] <= LEVEL[ms]]
    for m in LEVEL:
        if LEVEL[m] <= LEVEL[ms] and not (root / f"reports/progress/{m}.md").is_file():
            errors.append(f"thiếu reports/progress/{m}.md")
    for p in targets:
        n = sum(1 for m in PLACEHOLDER.findall(read(p)) if LEVEL[m] <= LEVEL[ms])
        if n:
            errors.append(f"{p.relative_to(root)}: còn {n} trường phải điền đến mốc {ms}")
    return result(errors, "không phát hiện được trường đã xoá mà để trống; người rà soát phải đọc")


def check_readme(root, ms):
    heads = [l.lower() for l in read(root / "README.md").splitlines() if l.startswith("## ")]
    need = ["mục tiêu", "mô tả dữ liệu", "quy trình", "cài đặt", "giới hạn"]
    return result([f"README thiếu mục '{k}'" for k in need if not any(k in h for h in heads)])


def check_dictionary(root, ms):
    import yaml
    files = sorted((root / "data/processed").rglob("*.csv"))
    if not files:
        return (FAIL, ["chưa có CSV trong data/processed/"]) if LEVEL[ms] >= 3 else (SKIP, ["chưa có CSV trong data/processed/"])
    errors, described = [], {}
    with open(root / "data/data_dictionary.csv", newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            described.setdefault(r.get("file", "").strip(), set()).add(r.get("column", "").strip())
    manifest = yaml.safe_load(read(root / "data/manifest.yml")) or {}
    listed = {d.get("file") for d in manifest.get("datasets") or []}
    names = set()
    for p in files:
        rel = p.relative_to(root).as_posix()
        names.add(rel)
        with open(p, newline="", encoding="utf-8-sig") as f:
            cols = {c.strip() for c in next(csv.reader(f), [])}
        have = described.get(rel, set())
        errors += [f"{rel}: cột '{c}' chưa có trong từ điển" for c in sorted(cols - have)]
        errors += [f"{rel}: từ điển có cột thừa '{c}'" for c in sorted(have - cols)]
        if rel not in listed:
            errors.append(f"{rel}: chưa khai trong data/manifest.yml")
    errors += [f"từ điển mô tả tệp không tồn tại: {k}" for k in sorted(set(described) - names)]
    return result(errors)


def check_claims(root, ms):
    with open(root / "claims/claim_register.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return (FAIL, ["sổ tuyên bố trống"]) if LEVEL[ms] >= 3 else (SKIP, ["sổ tuyên bố trống"])
    errors, seen = [], set()
    for i, r in enumerate(rows, 2):
        v = {k: (r.get(k) or "").strip() for k in ["claim_id", "claim", "evidence_path", "effect_or_ci_or_level", "author", "reviewer"]}
        tag = v["claim_id"] or f"dòng {i}"
        errors += [f"{tag}: thiếu {k}" for k, x in v.items() if not x]
        if v["claim_id"] in seen:
            errors.append(f"{tag}: trùng mã")
        seen.add(v["claim_id"])
        path = v["evidence_path"].split("#")[0]
        if path:
            target = (root / path).resolve()
            if not target.is_relative_to(root.resolve()) or not target.is_file():
                errors.append(f"{tag}: không tìm thấy bằng chứng {path}")
        if v["author"] and v["author"] == v["reviewer"]:
            errors.append(f"{tag}: người rà soát trùng tác giả")
    return result(errors)


def find_dois(text):
    out = set()
    for d in re.findall(r"10\.\d{4,9}/[^\s|\]\[<>\"'`{}]+", text):
        while d and (d[-1] in ".,;:*_" or (d[-1] == ")" and d.count(")") > d.count("("))):
            d = d[:-1]
        out.add(d)
    return sorted(out)


def doi_exists(doi):
    """True/False; None nếu không kiểm tra được. Chỉ gửi DOI ra ngoài."""
    q = urllib.parse.quote(doi, safe="/")
    for url in (f"https://api.crossref.org/works/{q}", f"https://doi.org/api/handles/{q}"):
        try:
            urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bsds-check/1.0"}), timeout=20)
            return True
        except urllib.error.HTTPError as e:
            if e.code != 404:
                return None
        except Exception:
            return None
    return False


def check_dois(root, ms, offline=False):
    dois = find_dois(read(root / "docs/03_LITERATURE_REVIEW_TEMPLATE.md") + "\n" + read(root / "reports/final_report.md"))
    if not dois:
        return (FAIL, ["không tìm thấy DOI nào"]) if LEVEL[ms] >= 2 else (SKIP, ["chưa có DOI"])
    if offline:
        return SKIP, [f"chế độ ngoại tuyến, {len(dois)} DOI chưa tra"]
    found = {d: doi_exists(d) for d in dois}
    bad = [f"DOI không tồn tại: {d}" for d, v in found.items() if v is False]
    if bad:
        return FAIL, bad
    unknown = [f"không tra được: {d}" for d, v in found.items() if v is None]
    return (SKIP, unknown) if unknown else (OK, [f"{len(dois)} DOI tồn tại; chưa kiểm tra nội dung trích dẫn"])


def project_files(root):
    if (root / ".git").exists():
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, check=True).stdout
        return [root / n for n in out.decode().split("\0") if n and (root / n).is_file()]
    skip = {".venv", ".git", "__pycache__", ".pytest_cache", "export"}
    return [p for p in root.rglob("*") if p.is_file() and not skip & set(p.relative_to(root).parts)]


def scan_text(text):
    hits = []
    for name, pat in SECRETS.items():
        for m in re.finditer(pat, text):
            if name == "email" and ALLOWED_EMAIL.search(m.group(0)):
                continue
            hits.append((name, text.count("\n", 0, m.start()) + 1))
    return hits


def check_sensitive(root, ms):
    errors = []
    for p in project_files(root):
        rel = p.relative_to(root).as_posix()
        if rel.startswith("data/raw/") and p.name != ".gitkeep":
            errors.append(f"{rel}: dữ liệu thô không được đưa vào repo")
        if p.stat().st_size > MAX_BYTES:
            errors.append(f"{rel}: tệp lớn hơn 5 MB")
            continue
        if rel in ("LICENSE", "LICENSE-docs") or rel.startswith("tests/"):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        errors += [f"{rel}:{line}: nghi có {name}" for name, line in scan_text(text)]
    return result(errors, "chỉ là quét theo mẫu, không chứng minh dữ liệu đã ẩn danh; không quét tests/, tệp nhị phân, lịch sử Git")


def table_rows(text):
    rows = [l for l in text.splitlines() if l.startswith("|")]
    return [r for r in rows[2:] if r.strip("| ")]


def says_no_ai(text):
    return any(l.strip().strip('"').startswith(NO_AI) for l in text.splitlines())


def check_ai(root, ms):
    decl, log = read(root / "docs/AI_USAGE_DECLARATION.md"), read(root / "prompts/PROMPT_LOG.md")
    errors = []
    if PLACEHOLDER.search(decl):
        errors.append("khai báo AI còn trường chưa điền")
    elif not (says_no_ai(decl) or table_rows(decl)):
        errors.append("khai báo AI trống")
    if not (says_no_ai(log) or table_rows(log)):
        errors.append("nhật ký prompt trống")
    elif table_rows(decl) and not says_no_ai(decl) and not table_rows(log) and not PLACEHOLDER.search(decl):
        errors.append("khai báo có dùng AI nhưng nhật ký prompt nói không dùng")
    return result(errors)


def check_notebooks(root, ms, skip=False):
    if skip:
        return SKIP, ["bỏ qua theo yêu cầu"]
    try:
        import nbformat
        from nbclient import NotebookClient
    except ImportError:
        return SKIP, ["chưa cài nbformat, nbclient (chạy make setup)"]
    books = sorted((root / "notebooks").glob("*.ipynb"))
    if not books:
        return FAIL, ["không có notebook"]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "p"
        shutil.copytree(root, work, ignore=shutil.ignore_patterns(".venv", ".git", "export", "__pycache__"))
        for s in sorted((work / "data/scripts").glob("*.py")):
            r = subprocess.run([sys.executable, str(s)], cwd=work, capture_output=True, text=True, timeout=600)
            if r.returncode:
                return FAIL, [f"{s.name}: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'lỗi'}"]
        for b in books:
            nb = nbformat.read(work / "notebooks" / b.name, as_version=4)
            try:
                NotebookClient(nb, timeout=600, resources={"metadata": {"path": str(work / "notebooks")}}).execute()
            except Exception as e:
                return FAIL, [f"{b.name}: {type(e).__name__}: {str(e).strip().splitlines()[-1][:200]}"]
    return OK, [f"{len(books)} notebook chạy từ kernel sạch trên bản sao"]


CHECKS = ["1. Cấu trúc và biểu mẫu", "2. README đủ 5 mục", "3. Từ điển dữ liệu và manifest", "4. Sổ tuyên bố",
          "5. DOI", "6. Quét dữ liệu nhạy cảm", "7. Khai báo AI và nhật ký prompt", "8. Notebook chạy sạch"]


def run_checks(root, ms, offline=False, skip_notebooks=False):
    funcs = [check_structure, check_readme, check_dictionary, check_claims,
             lambda r, m: check_dois(r, m, offline), check_sensitive, check_ai,
             lambda r, m: check_notebooks(r, m, skip_notebooks)]
    out = []
    for name, f in zip(CHECKS, funcs):
        try:
            status, notes = f(root, ms)
        except Exception as e:
            status, notes = FAIL, [f"không đọc được: {type(e).__name__}: {e}"]
        out.append((name, status, notes))
    return out


def current_milestone(root):
    m = re.search(r"^milestone:\s*(M[1-4])\b", read(root / "project.yml"), re.M)
    return m.group(1) if m else "M1"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--milestone", choices=list(LEVEL))
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--skip-notebooks", action="store_true")
    ap.add_argument("--strict", action="store_true", help="CHƯA KIỂM TRA cũng tính là không đạt")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    ms = a.milestone or current_milestone(root)
    results = run_checks(root, ms, a.offline, a.skip_notebooks)
    print(f"Kiểm tra theo mốc {ms}\n")
    for name, status, notes in results:
        print(f"[{status}] {name}")
        for n in notes[:30]:
            print(f"    - {n}")
        if len(notes) > 30:
            print(f"    ... và {len(notes) - 30} dòng khác")
    count = {s: sum(r[1] == s for r in results) for s in (OK, FAIL, SKIP)}
    print("\n" + ", ".join(f"{k}: {v}" for k, v in count.items()))
    return 1 if count[FAIL] or (a.strict and count[SKIP]) else 0


if __name__ == "__main__":
    sys.exit(main())
