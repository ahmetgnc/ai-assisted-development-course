"""Quiz engine: card-selection strategies, their factory, and the session.

Design patterns used here:

* **Strategy** - :class:`QuizMode` is the abstract strategy for "which card
  comes next". :class:`SequentialMode`, :class:`RandomMode` and
  :class:`AdaptiveMode` are interchangeable concrete strategies.
* **Factory** - :func:`create_quiz_mode` builds the right strategy from the
  mode name the user typed on the command line.

:class:`QuizSession` is the strategy's context: it asks the current mode for
cards, checks answers, reports results back to the mode, and keeps the
session statistics. It never needs to know which mode it is running.
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from typing import Sequence

from data_loader import Flashcard


class QuizMode(ABC):
    """Abstract strategy that decides the order in which cards are asked."""

    def __init__(self, cards: Sequence[Flashcard]) -> None:
        """Store the deck for this quiz.

        Args:
            cards: The cards to quiz on.

        Raises:
            ValueError: If ``cards`` is empty.
        """
        if not cards:
            raise ValueError("A quiz needs at least one card.")
        self._cards: list[Flashcard] = list(cards)

    @abstractmethod
    def next_card(self) -> Flashcard | None:
        """Return the next card to ask, or ``None`` when the quiz is over."""

    def record_answer(self, card: Flashcard, correct: bool) -> None:
        """Receive the result of the last question.

        Modes that do not adapt to the user's answers ignore it.

        Args:
            card: The card that was just answered.
            correct: Whether the answer was correct.
        """


class SequentialMode(QuizMode):
    """Ask every card once, in deck order (1 to N)."""

    def __init__(self, cards: Sequence[Flashcard]) -> None:
        """Prepare a sequential pass over ``cards``."""
        super().__init__(cards)
        self._position = 0

    def next_card(self) -> Flashcard | None:
        """Return the next card in deck order."""
        if self._position >= len(self._cards):
            return None
        card = self._cards[self._position]
        self._position += 1
        return card


class RandomMode(SequentialMode):
    """Ask every card once, in shuffled order."""

    def __init__(
        self, cards: Sequence[Flashcard], rng: random.Random | None = None
    ) -> None:
        """Shuffle a copy of ``cards``.

        Args:
            cards: The cards to quiz on. The caller's sequence is not changed.
            rng: Random generator to use; pass a seeded one for repeatable
                order (for example, in tests).
        """
        super().__init__(cards)
        (rng or random.Random()).shuffle(self._cards)


class AdaptiveMode(QuizMode):
    """Ask every card, and bring missed cards back before the remaining ones.

    When a card is answered incorrectly it is put back into the queue
    ``retry_gap`` positions ahead, so it is asked again soon (ahead of cards
    the user has not seen yet) but not immediately. A card is asked at most
    ``max_attempts`` times, so the quiz always ends.
    """

    def __init__(
        self,
        cards: Sequence[Flashcard],
        retry_gap: int = 1,
        max_attempts: int = 3,
    ) -> None:
        """Prepare the queue of cards.

        Args:
            cards: The cards to quiz on.
            retry_gap: How many other cards are asked before a missed card
                comes back (``0`` repeats it immediately).
            max_attempts: Maximum number of times a single card is asked.

        Raises:
            ValueError: If ``cards`` is empty, ``retry_gap`` is negative or
                ``max_attempts`` is less than 1.
        """
        super().__init__(cards)
        if retry_gap < 0:
            raise ValueError("retry_gap must be 0 or greater.")
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1.")
        self._retry_gap = retry_gap
        self._max_attempts = max_attempts
        self._queue: deque[Flashcard] = deque(self._cards)
        self._attempts: dict[Flashcard, int] = {}

    def next_card(self) -> Flashcard | None:
        """Return the card at the front of the queue."""
        if not self._queue:
            return None
        card = self._queue.popleft()
        self._attempts[card] = self._attempts.get(card, 0) + 1
        return card

    def record_answer(self, card: Flashcard, correct: bool) -> None:
        """Re-queue a missed card unless it has used all of its attempts."""
        if correct or self._attempts.get(card, 0) >= self._max_attempts:
            return
        position = min(self._retry_gap, len(self._queue))
        self._queue.insert(position, card)


MODES: dict[str, type[QuizMode]] = {
    "sequential": SequentialMode,
    "random": RandomMode,
    "adaptive": AdaptiveMode,
}


def create_quiz_mode(
    name: str, cards: Sequence[Flashcard], rng: random.Random | None = None
) -> QuizMode:
    """Factory: build the quiz mode that matches ``name``.

    Args:
        name: Mode name (``sequential``, ``random`` or ``adaptive``);
            case-insensitive.
        cards: The deck to quiz on.
        rng: Optional random generator, used only by the random mode.

    Returns:
        A ready-to-use :class:`QuizMode`.

    Raises:
        ValueError: If ``name`` is not a known mode or ``cards`` is empty.

    Example:
        >>> deck = [Flashcard("DNS", "Domain Name System")]
        >>> type(create_quiz_mode("adaptive", deck)).__name__
        'AdaptiveMode'
    """
    key = name.strip().lower()
    if key not in MODES:
        choices = ", ".join(MODES)
        raise ValueError(f"Unknown quiz mode '{name}'. Choose one of: {choices}.")
    if key == "random":
        return RandomMode(cards, rng=rng)
    return MODES[key](cards)


def is_correct_answer(answer: str, expected: str) -> bool:
    """Compare an answer with the card's back, ignoring case and outer spaces.

    Example:
        >>> is_correct_answer("  domain name SYSTEM ", "Domain Name System")
        True
    """
    return answer.strip().casefold() == expected.strip().casefold()


@dataclass
class CardStats:
    """How often one card was asked and answered correctly."""

    attempts: int = 0
    correct: int = 0


@dataclass
class SessionStats:
    """Results of a quiz session."""

    total_questions: int = 0
    correct_answers: int = 0
    missed_terms: list[str] = field(default_factory=list)
    per_card: dict[str, CardStats] = field(default_factory=dict)

    @property
    def accuracy(self) -> float:
        """Percentage of correct answers (0.0 when nothing was answered)."""
        if self.total_questions == 0:
            return 0.0
        return self.correct_answers / self.total_questions * 100

    def record(self, card: Flashcard, correct: bool) -> None:
        """Add the result of one answered question."""
        self.total_questions += 1
        card_stats = self.per_card.setdefault(card.front, CardStats())
        card_stats.attempts += 1
        if correct:
            self.correct_answers += 1
            card_stats.correct += 1
        elif card.front not in self.missed_terms:
            self.missed_terms.append(card.front)


@dataclass(frozen=True)
class AnswerResult:
    """Outcome of one submitted answer."""

    card: Flashcard
    correct: bool


class QuizSession:
    """Runs a quiz with any :class:`QuizMode` strategy and tracks the stats."""

    def __init__(self, mode: QuizMode) -> None:
        """Create a session that takes its cards from ``mode``."""
        self._mode = mode
        self._current: Flashcard | None = None
        self.stats = SessionStats()

    def next_card(self) -> Flashcard | None:
        """Return the next card to ask, or ``None`` when the quiz is over."""
        self._current = self._mode.next_card()
        return self._current

    def submit_answer(self, answer: str) -> AnswerResult:
        """Check an answer for the current card and record the result.

        Raises:
            RuntimeError: If there is no current card to answer.
        """
        if self._current is None:
            raise RuntimeError("There is no question to answer.")
        card = self._current
        correct = is_correct_answer(answer, card.back)
        self.stats.record(card, correct)
        self._mode.record_answer(card, correct)
        self._current = None
        return AnswerResult(card=card, correct=correct)
