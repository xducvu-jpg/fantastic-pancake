import csv, re, shutil, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_project as cp

DOI = "10.1016/j.jcm.2016.02.012"


@pytest.fixture
def blank(tmp_path):
    """Bản sao mẫu trống, không phụ thuộc nội dung nhóm đã điền."""
    dst = tmp_path / "p"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", ".venv", "export", "__pycache__", ".pytest_cache", "raw"))
    (dst / "data/raw").mkdir(parents=True)
    return dst


@pytest.fixture
def filled(blank, monkeypatch):
    """Dự án tối thiểu hợp lệ ở mốc M4."""
    for p in blank.rglob("*"):
        if p.suffix in (".md", ".yml") and p.is_file():
            p.write_text(re.sub(r"\[ĐIỀN M[1-4]:[^\]]*\]", "đã điền", p.read_text(encoding="utf-8")), encoding="utf-8")
    for old in (blank / "data/processed").glob("*.csv"):
        old.unlink()
    for old in (blank / "data/scripts").glob("*.py"):
        old.unlink()
    (blank / "data/processed/d.csv").write_text("id,x\n1,2\n", encoding="utf-8")
    (blank / "data/data_dictionary.csv").write_text("file,column,description,type,unit,valid_range\ndata/processed/d.csv,id,m,int,,\ndata/processed/d.csv,x,m,float,,\n", encoding="utf-8")
    (blank / "data/manifest.yml").write_text("datasets:\n- file: data/processed/d.csv\n  source: tổng hợp\n  license: CC0\n  redistributable: true\n  synthetic: true\n", encoding="utf-8")
    with open(blank / "prompts/PROMPT_LOG.md", "a", encoding="utf-8") as f:
        f.write("| 2026-01-01 | công cụ | p | mục đích | đầu ra | đã kiểm |\n")
    (blank / "claims/claim_register.csv").write_text("claim_id,claim,evidence_path,effect_or_ci_or_level,p_value,author,reviewer\nC01,a,data/processed/d.csv,CI 1-2,,TV1,TV2\n", encoding="utf-8")
    (blank / "docs/03_LITERATURE_REVIEW_TEMPLATE.md").write_text(f"# 03\nDOI {DOI}.\n", encoding="utf-8")
    (blank / "reports/final_report.md").write_text("# Báo cáo\nx\n", encoding="utf-8")
    for p in (blank / "notebooks").glob("*.ipynb"):
        p.unlink()
    import nbformat
    nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell("print(1)")])
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nbformat.write(nb, blank / "notebooks/01.ipynb")
    monkeypatch.setattr(cp, "doi_exists", lambda d: True)
    return blank
