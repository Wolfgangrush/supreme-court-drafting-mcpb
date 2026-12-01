"""Unit and consistency tests for the wolfgang_rush Supreme Court Drafting MCPB."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server import main  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_approved_dirs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    main._APPROVED_CASE_DIRS.clear()
    monkeypatch.setattr(main, "DEFAULT_DRAFTS_ROOT", tmp_path / "drafts-root")


def test_list_case_types() -> None:
    res = main.list_case_types()
    assert res["case_types"] == main.CASE_TYPES
    assert len(res["case_types"]) == 6
    assert set(res["acronym_to_case_type"].values()) == set(main.CASE_TYPES)
    assert "Section 446 BNSS" in res["descriptions"]["transfer-petition"]


def test_get_case_type_format_valid_and_invalid() -> None:
    for case_type in main.CASE_TYPES:
        text = main.get_case_type_format(case_type)
        assert f"# Case-type skill: {case_type}" in text
        assert "# Format expected from user" in text

    err = main.get_case_type_format("nonexistent-type")
    assert err.startswith("Error: unknown case_type")


def test_get_agent_instructions_full_and_individual() -> None:
    full = main.get_agent_instructions()
    assert full == main.FULL_ORCHESTRATION_SCRIPT
    assert main.get_agent_instructions("full") == main.FULL_ORCHESTRATION_SCRIPT

    steps = re.findall(r"^## STEP (\d+)\b", full, flags=re.MULTILINE)
    assert steps == [str(i) for i in range(1, 13)]

    for agent_name in main.AGENT_NAMES:
        body = main.get_agent_instructions(agent_name)
        assert f"name: {agent_name}" in body

    err = main.get_agent_instructions("unknown-agent")
    assert err.startswith("Error: unknown agent_name")


def test_get_pleading_base() -> None:
    base = main.get_pleading_base()
    assert "# Supreme Court Pleading Base" in base
    assert "# Supreme Court Registry Formatting Rules" in base
    assert "# Common Drafting Discipline" in base


def test_read_case_folder_reads_text_and_skips_unsupported(tmp_path: Path) -> None:
    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "facts.md").write_text("# Facts\nItem 1", encoding="utf-8")
    (case_dir / "notes.txt").write_text("Plain text note", encoding="utf-8")
    (case_dir / ".hidden.txt").write_text("Should be skipped", encoding="utf-8")
    (case_dir / "image.png").write_bytes(b"\x89PNG")

    res = main.read_case_folder(str(case_dir))
    assert "error" not in res
    assert res["file_count"] == 2
    assert res["files"]["facts.md"] == "# Facts\nItem 1"
    assert res["files"]["notes.txt"] == "Plain text note"
    assert ".hidden.txt" not in res["files"]
    assert res["outside_drafts_root"] is True
    assert any("Skipped unsupported file type: image.png" in w for w in res["warnings"])


def test_read_case_folder_invalid_dir(tmp_path: Path) -> None:
    res = main.read_case_folder(str(tmp_path / "does-not-exist"))
    assert "error" in res
    assert res["file_count"] == 0


def test_read_case_folder_rejects_dot_prefixed_root(tmp_path: Path) -> None:
    hidden_dir = tmp_path / ".ssh"
    hidden_dir.mkdir()
    (hidden_dir / "key.txt").write_text("secret", encoding="utf-8")

    res = main.read_case_folder(str(hidden_dir))
    assert "error" in res
    assert res["file_count"] == 0
    assert res["files"] == {}


def test_read_case_folder_skips_symlinks(tmp_path: Path) -> None:
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    secret_file = outside_dir / "secret.txt"
    secret_file.write_text("TOP SECRET", encoding="utf-8")

    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "ok.txt").write_text("safe", encoding="utf-8")
    (case_dir / "escape.txt").symlink_to(secret_file)
    (case_dir / "escape_dir").symlink_to(outside_dir, target_is_directory=True)

    res = main.read_case_folder(str(case_dir))
    assert res["file_count"] == 1
    assert list(res["files"].keys()) == ["ok.txt"]
    assert "TOP SECRET" not in json.dumps(res)
    assert any("symlink" in w.lower() for w in res["warnings"])


def test_read_case_folder_enforces_size_and_count_caps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(main, "MAX_FILE_BYTES", 50)
    monkeypatch.setattr(main, "MAX_CASE_FILES", 2)

    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "01-big.txt").write_text("x" * 100, encoding="utf-8")
    (case_dir / "02-a.txt").write_text("ok1", encoding="utf-8")
    (case_dir / "03-b.txt").write_text("ok2", encoding="utf-8")
    (case_dir / "04-c.txt").write_text("ok3", encoding="utf-8")

    res = main.read_case_folder(str(case_dir))
    assert res["file_count"] == 2
    assert "01-big.txt" not in res["files"]
    assert "04-c.txt" not in res["files"]
    assert any("exceeds" in w for w in res["warnings"])
    assert any("File count limit" in w for w in res["warnings"])


def test_read_case_folder_enforces_total_byte_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(main, "MAX_TOTAL_BYTES", 50)

    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "01.txt").write_text("a" * 30, encoding="utf-8")
    (case_dir / "02.txt").write_text("b" * 30, encoding="utf-8")

    res = main.read_case_folder(str(case_dir))
    assert res["file_count"] == 1
    assert "01.txt" in res["files"]
    assert "02.txt" not in res["files"]
    assert any("Total size limit" in w for w in res["warnings"])


def test_read_case_folder_pdf_and_docx_subprocess_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "order.pdf").write_bytes(b"%PDF-1.4")
    (case_dir / "memo.docx").write_bytes(b"PK")

    def fake_ok(cmd: list[str], **_: object) -> SimpleNamespace:
        if cmd[0] == "pdftotext":
            return SimpleNamespace(returncode=0, stdout="PDF TEXT", stderr="")
        return SimpleNamespace(returncode=0, stdout="DOCX TEXT", stderr="")

    monkeypatch.setattr(main.subprocess, "run", fake_ok)
    ok_res = main.read_case_folder(str(case_dir))
    assert ok_res["files"]["order.pdf"] == "PDF TEXT"
    assert ok_res["files"]["memo.docx"] == "DOCX TEXT"

    def fake_fail(cmd: list[str], **_: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=1, stdout="", stderr="parse failure")

    monkeypatch.setattr(main.subprocess, "run", fake_fail)
    fail_res = main.read_case_folder(str(case_dir))
    assert "text not extracted" in fail_res["files"]["order.pdf"]
    assert "text not extracted" in fail_res["files"]["memo.docx"]
    assert len(fail_res["warnings"]) == 2

    def fake_missing(cmd: list[str], **_: object) -> SimpleNamespace:
        raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(main.subprocess, "run", fake_missing)
    missing_res = main.read_case_folder(str(case_dir))
    assert "pdftotext not installed" in missing_res["files"]["order.pdf"]
    assert "pandoc not installed" in missing_res["files"]["memo.docx"]
    assert any("Windows" in w for w in missing_res["warnings"])

    def fake_timeout(cmd: list[str], **_: object) -> SimpleNamespace:
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=30)

    monkeypatch.setattr(main.subprocess, "run", fake_timeout)
    timeout_res = main.read_case_folder(str(case_dir))
    assert "extraction timed out" in timeout_res["files"]["order.pdf"]
    assert "extraction timed out" in timeout_res["files"]["memo.docx"]


def test_create_case_folder_and_save_artifact(tmp_path: Path) -> None:
    bad = main.create_case_folder("invalid-type")
    assert "error" in bad

    created = main.create_case_folder("slp-civil", base_dir=str(tmp_path))
    case_folder = Path(created["case_folder"])
    assert case_folder.is_dir()
    assert (case_folder / "inputs").is_dir()
    readme_text = (case_folder / "README.md").read_text(encoding="utf-8")
    assert "privacy-firewalled" not in readme_text

    saved = main.save_artifact(str(case_folder), "case-facts.md", "# Facts")
    assert saved["success"] is True
    assert (case_folder / "case-facts.md").read_text(encoding="utf-8") == "# Facts"

    saved_input = main.save_artifact(str(case_folder), "inputs/01-order.txt", "Order text")
    assert saved_input["success"] is True
    assert (case_folder / "inputs" / "01-order.txt").read_text(encoding="utf-8") == "Order text"

    for blocked_docx in ("draft-v1.docx", "draft-v2.docx", "final-draft.docx"):
        res_docx = main.save_artifact(str(case_folder), blocked_docx, "not a docx")
        assert res_docx["success"] is False

    res_other_dir = main.save_artifact(str(case_folder), "other/file.txt", "nope")
    assert res_other_dir["success"] is False

    res_abs = main.save_artifact(str(case_folder), "/tmp/abs.txt", "nope")
    assert res_abs["success"] is False

    res_trav = main.save_artifact(str(case_folder), "../escape.txt", "nope")
    assert res_trav["success"] is False


def test_save_draft_as_docx_confinement_extension_and_pandoc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outside_docx = tmp_path / "outside.docx"
    outside_res = main.save_draft_as_docx("# Draft", str(outside_docx))
    assert outside_res["success"] is False
    assert not outside_docx.exists()

    created = main.create_case_folder("slp-civil")
    case_dir = Path(created["case_folder"])

    bad_ext = main.save_draft_as_docx("# Draft", str(case_dir / "draft-v1.txt"))
    assert bad_ext["success"] is False

    uncreated_case_docx = main.DEFAULT_DRAFTS_ROOT / "nonexistent-case" / "draft-v1.docx"
    uncreated_res = main.save_draft_as_docx("# Draft", str(uncreated_case_docx))
    assert uncreated_res["success"] is False

    def fake_pandoc_ok(cmd: list[str], **_: object) -> SimpleNamespace:
        out_idx = cmd.index("-o") + 1
        Path(cmd[out_idx]).write_bytes(b"PK\x03\x04fake-docx")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(main.subprocess, "run", fake_pandoc_ok)
    target_docx = case_dir / "final-draft.docx"
    ok_res = main.save_draft_as_docx("# Final Draft", str(target_docx))
    assert ok_res["success"] is True
    assert target_docx.exists()
    assert not (case_dir / ".final-draft.tmp.md").exists()

    def fake_pandoc_fail(cmd: list[str], **_: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=1, stdout="", stderr="pandoc error")

    monkeypatch.setattr(main.subprocess, "run", fake_pandoc_fail)
    assert main.save_draft_as_docx("# Draft", str(case_dir / "draft-v1.docx"))["success"] is False

    def fake_pandoc_missing(cmd: list[str], **_: object) -> SimpleNamespace:
        raise FileNotFoundError("pandoc")

    monkeypatch.setattr(main.subprocess, "run", fake_pandoc_missing)
    missing_res = main.save_draft_as_docx("# Draft", str(case_dir / "draft-v1.docx"))
    assert missing_res["success"] is False
    assert "pandoc not installed" in missing_res["error"]

    def fake_pandoc_timeout(cmd: list[str], **_: object) -> SimpleNamespace:
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=60)

    monkeypatch.setattr(main.subprocess, "run", fake_pandoc_timeout)
    timeout_res = main.save_draft_as_docx("# Draft", str(case_dir / "draft-v1.docx"))
    assert timeout_res["success"] is False
    assert "timed out" in timeout_res["error"]


def test_repo_consistency_and_privacy_truthfulness() -> None:
    manifest = json.loads((REPO_ROOT / "manifest.json").read_text(encoding="utf-8"))
    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    security_text = (REPO_ROOT / "SECURITY.md").read_text(encoding="utf-8")
    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    privacy_text = (REPO_ROOT / "PRIVACY.md").read_text(encoding="utf-8")

    assert manifest["version"] == "0.1.7"
    assert 'version = "0.1.7"' in pyproject_text
    assert "| 0.1.7" in security_text
    assert '"mcp[cli]>=1.0.0,<2"' in pyproject_text

    manifest_tools = {t["name"] for t in manifest["tools"]}
    assert manifest_tools == {
        "list_case_types",
        "get_case_type_format",
        "get_agent_instructions",
        "get_pleading_base",
        "read_case_folder",
        "save_draft_as_docx",
        "create_case_folder",
        "save_artifact",
    }

    for doc in (manifest["description"], manifest["long_description"], readme_text, privacy_text):
        lower = doc.lower()
        assert "zero data leaves" not in lower
        assert "llm-blind" not in lower
        assert "l1 substitution" not in lower

    assert "12-step orchestration script" in readme_text
    assert "create_case_folder" in readme_text
    assert "save_artifact" in readme_text
    assert "Windows" in readme_text

    for md_file in list((REPO_ROOT / "agents").rglob("*.md")) + list((REPO_ROOT / "skills").rglob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        assert "${CLAUDE_PLUGIN_ROOT}" not in content, md_file
        assert "textutil" not in content, md_file
        assert "STYLE.FAIL_STOP" not in content, md_file
        assert "SKELETON v0.0.1" not in content, md_file
        assert "NOTICE.md" not in content, md_file
        for ln in content.splitlines():  # may be named only to deny it ("no python-docx fallback")
            if "python-docx" in ln:
                assert re.search(r"\b(no|not|never)\b", ln, re.I), md_file
        assert "write `STOP.flag`" not in content, md_file
        assert "write `HALT.flag`" not in content, md_file

    slp_crim = (REPO_ROOT / "skills" / "slp-criminal-draft" / "SKILL.md").read_text(encoding="utf-8")
    refiner = (REPO_ROOT / "agents" / "refiner" / "refiner.md").read_text(encoding="utf-8")
    for text in (slp_crim, refiner):
        assert "Section 528 of the Bharatiya Nagarik Suraksha Sanhita 2023" in text
        assert "Section 482 of the Code of Criminal Procedure 1973" in text

    base_skill = (REPO_ROOT / "skills" / "_sc_pleading_base" / "SKILL.md").read_text(encoding="utf-8")
    assert "Order XLVII of the Supreme Court Rules, 2013" in base_skill

    tp_skill = (REPO_ROOT / "skills" / "transfer-petition-draft" / "SKILL.md").read_text(encoding="utf-8")
    assert "Section 446 of the Bharatiya Nagarik Suraksha Sanhita" in tp_skill
    assert "Section 406 of the Bharatiya" not in tp_skill
