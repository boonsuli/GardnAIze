"""Offline prompt persistence without overwriting historical files."""
from pathlib import Path


def write_prompt(path: Path, prompt: str) -> bool:
    """Return True on creation, False if identical; reject different content."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = prompt.encode("utf-8")
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() == data:
            return False
        raise FileExistsError(
            f"Existing prompt differs: {path}. Choose a new output path; "
            "the existing file was preserved."
        ) from None
    return True
