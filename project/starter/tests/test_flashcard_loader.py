"""Tests for the data layer: data_loader.py and utils/file_handler.py."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from data_loader import Flashcard, FlashcardLoadError, load_flashcards
from utils.file_handler import FileHandlerError, read_json_file

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def write_json(tmp_path: Path, data: Any, name: str = "deck.json") -> Path:
    """Write ``data`` as JSON into a temporary file and return its path."""
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_valid_flashcards_array(tmp_path: Path) -> None:
    path = write_json(
        tmp_path,
        [
            {"front": "API", "back": "Application Programming Interface"},
            {"front": "DNS", "back": "Domain Name System"},
        ],
    )

    cards = load_flashcards(path)

    assert cards == [
        Flashcard("API", "Application Programming Interface"),
        Flashcard("DNS", "Domain Name System"),
    ]


def test_load_valid_flashcards_object(tmp_path: Path) -> None:
    path = write_json(tmp_path, {"cards": [{"front": "def", "back": "function"}]})

    assert load_flashcards(path) == [Flashcard("def", "function")]


def test_load_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text('[{"front": "API", "back": }]', encoding="utf-8")

    with pytest.raises(FlashcardLoadError, match="not valid JSON"):
        load_flashcards(path)


def test_load_missing_required_field(tmp_path: Path) -> None:
    path = write_json(tmp_path, [{"front": "API"}])

    with pytest.raises(FlashcardLoadError, match="card #1 .*'back'"):
        load_flashcards(path)


def test_load_missing_front_field_names_card_position(tmp_path: Path) -> None:
    path = write_json(tmp_path, [{"front": "A", "back": "B"}, {"back": "C"}])

    with pytest.raises(FlashcardLoadError, match="card #2 .*'front'"):
        load_flashcards(path)


def test_load_missing_file_reports_path(tmp_path: Path) -> None:
    with pytest.raises(FlashcardLoadError, match="File not found"):
        load_flashcards(tmp_path / "missing.json")


def test_load_directory_instead_of_file(tmp_path: Path) -> None:
    with pytest.raises(FlashcardLoadError, match="Not a file"):
        load_flashcards(tmp_path)


def test_load_non_utf8_file(tmp_path: Path) -> None:
    path = tmp_path / "latin1.json"
    path.write_bytes(b'[{"front": "caf\xe9", "back": "x"}]')

    with pytest.raises(FlashcardLoadError, match="not valid UTF-8"):
        load_flashcards(path)


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ([], "no cards"),
        ({"cards": []}, "no cards"),
        ({"deck": []}, "'cards' key"),
        ({"cards": "API"}, "'cards' must be a list"),
        ("just a string", "got str"),
        (42, "got int"),
        (["API"], "card #1 must be an object"),
        ([{"front": "", "back": "x"}], "non-empty string"),
        ([{"front": "API", "back": "   "}], "non-empty string"),
        ([{"front": "API", "back": 3}], "non-empty string"),
        ([{"front": None, "back": "x"}], "non-empty string"),
    ],
)
def test_load_rejects_invalid_structure(
    tmp_path: Path, data: Any, message: str
) -> None:
    path = write_json(tmp_path, data)

    with pytest.raises(FlashcardLoadError, match=message):
        load_flashcards(path)


def test_load_strips_whitespace_and_ignores_extra_fields(tmp_path: Path) -> None:
    path = write_json(
        tmp_path, [{"front": "  CPU ", "back": " Central Processing Unit\n", "x": 1}]
    )

    assert load_flashcards(path) == [Flashcard("CPU", "Central Processing Unit")]


@pytest.mark.parametrize(
    ("file_name", "expected_count"),
    [("glossary.json", 10), ("python_basics.json", 8)],
)
def test_sample_decks_load(file_name: str, expected_count: int) -> None:
    cards = load_flashcards(DATA_DIR / file_name)

    assert len(cards) == expected_count


def test_read_json_file_returns_decoded_data(tmp_path: Path) -> None:
    path = write_json(tmp_path, {"cards": [1, 2]})

    assert read_json_file(path) == {"cards": [1, 2]}
    assert read_json_file(str(path)) == {"cards": [1, 2]}


def test_read_json_file_wraps_os_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_json(tmp_path, [])

    def deny(*_args: Any, **_kwargs: Any) -> str:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "read_text", deny)

    with pytest.raises(FileHandlerError, match="Could not read .*Permission denied"):
        read_json_file(path)
