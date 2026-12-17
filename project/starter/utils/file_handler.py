"""Low-level file helpers for reading JSON data files.

This module knows nothing about flashcards. It only turns the many ways
reading a JSON file can fail into a single exception type with a
human-readable message, so callers never have to show a raw traceback.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class FileHandlerError(Exception):
    """Raised when a JSON file cannot be found, read, or parsed."""


def read_json_file(path: str | Path) -> Any:
    """Read a UTF-8 JSON file and return the decoded Python object.

    Args:
        path: Path to the JSON file.

    Returns:
        The decoded JSON value (usually a ``list`` or ``dict``).

    Raises:
        FileHandlerError: If the file is missing, is a directory, cannot be
            read, is not valid UTF-8, or does not contain valid JSON.

    Example:
        >>> read_json_file("data/glossary.json")  # doctest: +SKIP
        [{'front': 'API', 'back': 'Application Programming Interface'}, ...]
    """
    file_path = Path(path)

    if not file_path.exists():
        raise FileHandlerError(f"File not found: '{file_path}'.")
    if not file_path.is_file():
        raise FileHandlerError(f"Not a file: '{file_path}'.")

    try:
        text = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise FileHandlerError(f"File '{file_path}' is not valid UTF-8 text.") from exc
    except OSError as exc:
        raise FileHandlerError(
            f"Could not read '{file_path}': {exc.strerror or exc}."
        ) from exc

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise FileHandlerError(
            f"File '{file_path}' is not valid JSON "
            f"(line {exc.lineno}, column {exc.colno}: {exc.msg})."
        ) from exc
