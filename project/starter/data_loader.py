"""Load and validate flashcard decks.

Two JSON layouts are supported:

* Array format: ``[{"front": "...", "back": "..."}, ...]``
* Object format: ``{"cards": [{"front": "...", "back": "..."}, ...]}``

Every problem with a deck is reported as a :class:`FlashcardLoadError`
whose message tells the user what is wrong and where.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from utils.file_handler import FileHandlerError, read_json_file

REQUIRED_FIELDS: tuple[str, ...] = ("front", "back")


class FlashcardLoadError(Exception):
    """Raised when a flashcard deck cannot be loaded or is invalid."""


@dataclass(frozen=True)
class Flashcard:
    """A single flashcard.

    Attributes:
        front: The prompt shown to the user (for example, a term).
        back: The expected answer (for example, its definition).
    """

    front: str
    back: str


def load_flashcards(path: str | Path) -> list[Flashcard]:
    """Load a flashcard deck from a JSON file.

    Args:
        path: Path to a deck in array or object format.

    Returns:
        The cards in the order they appear in the file.

    Raises:
        FlashcardLoadError: If the file cannot be read, is not valid JSON,
            or does not have the expected structure.
    """
    try:
        data = read_json_file(path)
    except FileHandlerError as exc:
        raise FlashcardLoadError(str(exc)) from exc
    return parse_flashcards(data, source=str(path))


def parse_flashcards(data: Any, source: str = "deck") -> list[Flashcard]:
    """Validate decoded JSON data and convert it into flashcards.

    Args:
        data: The decoded JSON value.
        source: A label (usually the file name) used in error messages.

    Returns:
        The validated cards.

    Raises:
        FlashcardLoadError: If the structure or any card is invalid.

    Example:
        >>> parse_flashcards([{"front": "CPU", "back": "Central Processing Unit"}])
        [Flashcard(front='CPU', back='Central Processing Unit')]
    """
    entries = _extract_entries(data, source)
    if not entries:
        raise FlashcardLoadError(f"{source}: the deck contains no cards.")
    return [
        _parse_card(entry, position, source)
        for position, entry in enumerate(entries, start=1)
    ]


def _extract_entries(data: Any, source: str) -> list[Any]:
    """Return the list of raw card entries for either supported format."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if "cards" not in data:
            raise FlashcardLoadError(
                f"{source}: an object deck must have a 'cards' key."
            )
        cards = data["cards"]
        if not isinstance(cards, list):
            raise FlashcardLoadError(f"{source}: 'cards' must be a list of cards.")
        return cards
    raise FlashcardLoadError(
        f"{source}: expected a list of cards or an object with a 'cards' list, "
        f"got {type(data).__name__}."
    )


def _parse_card(entry: Any, position: int, source: str) -> Flashcard:
    """Validate one raw entry and build a :class:`Flashcard` from it."""
    if not isinstance(entry, dict):
        raise FlashcardLoadError(f"{source}: card #{position} must be an object.")

    values: dict[str, str] = {}
    for field in REQUIRED_FIELDS:
        if field not in entry:
            raise FlashcardLoadError(
                f"{source}: card #{position} is missing the required "
                f"'{field}' field."
            )
        value = entry[field]
        if not isinstance(value, str) or not value.strip():
            raise FlashcardLoadError(
                f"{source}: card #{position} field '{field}' must be "
                "a non-empty string."
            )
        values[field] = value.strip()

    return Flashcard(front=values["front"], back=values["back"])
