import pytest
import export_case_study as ex

NAME = "Nguoi Thu Nghiem"


@pytest.fixture
def ready(filled):
    c = filled / "reports/case_study"
    (c / "CASE_STUDY.md").write_text("# Case\nnội dung\n", encoding="utf-8")
    (c / "metadata.yml").write_text("slug: thu\nchapter: 3\ntitle: t\nclo: [CLO2]\nmethods: [m]\ndifficulty: cơ bản\nduration_minutes: 90\napproval:\n  instructor: GV\n  date: 2026-01-01\n", encoding="utf-8")
    (filled / "project.yml").write_text("milestone: M4\nmembers:\n- id: TV1\n- id: TV2\n", encoding="utf-8")
    consent(filled)
    return filled


def consent(root, second="| TV2 | Có | Ẩn danh | | 2026-01-01 | tủ hồ sơ |"):
    (root / "reports/case_study/CONSENT.md").write_text(
        "| a | b | c | d | e | f |\n|---|---|---|---|---|---|\n"
        f"| TV1 | Có | Tên | {NAME} | 2026-01-01 | tủ hồ sơ |\n{second}\n", encoding="utf-8")


def edit(root, rel, old, new):
    p = root / rel
    p.write_text(p.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def test_export_ok(ready, tmp_path):
    path, errors = ex.export(ready, tmp_path / "out")
    assert not errors, errors
    assert path.name == "ch03_thu"
    for item in ["README.md", "data/processed/d.csv", "data/manifest.yml", "notebooks", "figures", "report", "requirements.txt"]:
        assert (path / item).exists(), item
    assert not (path / "prompts").exists() and not (path / "project.yml").exists()
    assert NAME in (path / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("breaker", [
    lambda r: consent(r, "| TV2 | Không | Ẩn danh | | 2026-01-01 | x |"),
    lambda r: consent(r, ""),
    lambda r: edit(r, "data/manifest.yml", "redistributable: true", "redistributable: false"),
    lambda r: edit(r, "claims/claim_register.csv", "TV2", "TV1"),
    lambda r: edit(r, "reports/case_study/metadata.yml", "instructor: GV", "instructor: ''"),
    lambda r: edit(r, "reports/case_study/CASE_STUDY.md", "nội dung", "[ĐIỀN CASE: x]"),
])
def test_export_refuses(ready, tmp_path, breaker):
    breaker(ready)
    path, errors = ex.export(ready, tmp_path / "out")
    assert path is None and errors
    assert not (tmp_path / "out").exists()


def test_unchecked_blocks_export(ready, tmp_path):
    path, errors = ex.export(ready, tmp_path / "out", offline=True)
    assert path is None and any("CHƯA KIỂM TRA" in e for e in errors)


def test_anonymous_name_leak(ready, tmp_path):
    consent(ready, "| TV2 | Có | Ẩn danh | Ban An Danh | 2026-01-01 | x |")
    with open(ready / "reports/final_report.md", "a", encoding="utf-8") as f:
        f.write("Cảm ơn Ban An Danh.\n")
    path, errors = ex.export(ready, tmp_path / "out")
    assert path is None and errors


def test_trial_needs_synthetic(ready, tmp_path):
    edit(ready, "reports/case_study/metadata.yml", "instructor: GV", "instructor: ''")
    path, errors = ex.export(ready, tmp_path / "out", trial=True)
    assert not errors and "BẢN THỬ" in (path / "README.md").read_text(encoding="utf-8")
    edit(ready, "data/manifest.yml", "synthetic: true", "synthetic: false")
    assert ex.export(ready, tmp_path / "out2", trial=True)[0] is None


def test_figures_path_works_in_export(ready, tmp_path):
    import nbformat
    cell = "import sys; sys.path.insert(0, '../src')\nfrom paths import FIGURES\n(FIGURES / 'a.txt').write_text('x')"
    nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(cell)])
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nbformat.write(nb, ready / "notebooks/02.ipynb")
    (ready / "reports/figures").mkdir(exist_ok=True)
    path, errors = ex.export(ready, tmp_path / "out")
    assert not errors, errors
