import pytest
from enrichment.prompt_io import write_prompt


def test_create_prompt(tmp_path):
    path = tmp_path / "batch" / "prompt.txt"
    assert write_prompt(path, "Rôle\n") is True
    assert path.read_bytes() == "Rôle\n".encode("utf-8")


def test_identical_prompt_is_not_rewritten(tmp_path):
    path = tmp_path / "prompt.txt"
    write_prompt(path, "same")
    before = path.stat().st_mtime_ns
    assert write_prompt(path, "same") is False
    assert path.stat().st_mtime_ns == before


def test_different_prompt_is_preserved(tmp_path):
    path = tmp_path / "prompt.txt"
    write_prompt(path, "original")
    with pytest.raises(FileExistsError, match="Existing prompt differs"):
        write_prompt(path, "different")
    assert path.read_text() == "original"
