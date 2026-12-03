import shutil
import check_project as cp


def statuses(root, ms="M4", **kw):
    return [r[1] for r in cp.run_checks(root, ms, **kw)]


def test_filled_project_passes_all(filled):
    assert statuses(filled) == [cp.OK] * 8, cp.run_checks(filled, "M4")


def test_structure_fails(filled):
    shutil.rmtree(filled / "releases")
    assert cp.check_structure(filled, "M4")[0] == cp.FAIL


def test_placeholder_respects_milestone(filled):
    p = filled / "docs/08_PROJECT_REFLECTION_TEMPLATE.md"
    p.write_text("[ĐIỀN M4: x]", encoding="utf-8")
    assert cp.check_structure(filled, "M3")[0] == cp.OK
    assert cp.check_structure(filled, "M4")[0] == cp.FAIL


def test_readme_fails(filled):
    (filled / "README.md").write_text("# x\n## Mục tiêu\n", encoding="utf-8")
    assert cp.check_readme(filled, "M4")[0] == cp.FAIL


def test_dictionary_fails_and_skips(filled):
    (filled / "data/processed/d.csv").write_text("id,y\n1,2\n", encoding="utf-8")
    assert cp.check_dictionary(filled, "M4")[0] == cp.FAIL
    (filled / "data/processed/d.csv").unlink()
    assert cp.check_dictionary(filled, "M1")[0] == cp.SKIP


def test_claims_fail(filled):
    p = filled / "claims/claim_register.csv"
    head = p.read_text(encoding="utf-8").splitlines()[0]
    for row in ["C01,a,missing.md,CI,,TV1,TV2", "C01,a,README.md,CI,,TV1,TV1", "C01,a,README.md,,0.01,TV1,TV2", "C01,a,../x,CI,,TV1,TV2"]:
        p.write_text(f"{head}\n{row}\n", encoding="utf-8")
        assert cp.check_claims(filled, "M4")[0] == cp.FAIL, row


def test_doi(filled, monkeypatch):
    assert cp.find_dois("(10.1016/S0140-6736(86)90837-8).") == ["10.1016/S0140-6736(86)90837-8"]
    assert cp.check_dois(filled, "M4", offline=True)[0] == cp.SKIP
    monkeypatch.setattr(cp, "doi_exists", lambda d: False)
    assert cp.check_dois(filled, "M4")[0] == cp.FAIL
    monkeypatch.setattr(cp, "doi_exists", lambda d: None)
    assert cp.check_dois(filled, "M4")[0] == cp.SKIP


def test_sensitive_fails(filled):
    for text in ["lien he nguoi.that@truong.edu.vn", "goi 0912345678", "ghp_" + "a" * 36]:
        (filled / "docs/note.md").write_text(text, encoding="utf-8")
        assert cp.check_sensitive(filled, "M4")[0] == cp.FAIL, text
    (filled / "docs/note.md").unlink()
    (filled / "data/raw/a.csv").write_text("x", encoding="utf-8")
    assert cp.check_sensitive(filled, "M4")[0] == cp.FAIL


def test_ai_fails(filled):
    (filled / "prompts/PROMPT_LOG.md").write_text("# log\n", encoding="utf-8")
    assert cp.check_ai(filled, "M4")[0] == cp.FAIL


def test_notebook_fails_and_skips(filled):
    import nbformat
    nbformat.write(nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell("1/0")]), filled / "notebooks/02.ipynb")
    assert cp.check_notebooks(filled, "M4")[0] == cp.FAIL
    assert cp.check_notebooks(filled, "M4", skip=True)[0] == cp.SKIP


def test_blank_template_reports_missing(blank):
    r = cp.run_checks(blank, "M1", offline=True, skip_notebooks=True)
    if cp.PLACEHOLDER.search((blank / "README.md").read_text(encoding="utf-8")):
        assert r[0][1] == cp.FAIL
