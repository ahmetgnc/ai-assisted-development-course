"""Tests for quiz_engine.py: strategies, factory, answer checking and session."""

from __future__ import annotations

import random

import pytest

from data_loader import Flashcard
from quiz_engine import (
    AdaptiveMode,
    QuizMode,
    QuizSession,
    RandomMode,
    SequentialMode,
    SessionStats,
    create_quiz_mode,
    is_correct_answer,
)

CARDS = [
    Flashcard("A", "alpha"),
    Flashcard("B", "bravo"),
    Flashcard("C", "charlie"),
    Flashcard("D", "delta"),
]


def drain(mode: QuizMode, wrong: set[str] | None = None) -> list[str]:
    """Answer every card (wrong for fronts in ``wrong``) and list the order."""
    wrong = wrong or set()
    order: list[str] = []
    while (card := mode.next_card()) is not None:
        order.append(card.front)
        mode.record_answer(card, card.front not in wrong)
    return order


@pytest.mark.parametrize(
    ("name", "expected_class"),
    [
        ("sequential", SequentialMode),
        ("random", RandomMode),
        ("adaptive", AdaptiveMode),
        (" Adaptive ", AdaptiveMode),
        ("RANDOM", RandomMode),
    ],
)
def test_quiz_mode_factory(name: str, expected_class: type[QuizMode]) -> None:
    mode = create_quiz_mode(name, CARDS)

    assert type(mode) is expected_class
    assert isinstance(mode, QuizMode)


def test_quiz_mode_factory_rejects_unknown_mode() -> None:
    with pytest.raises(ValueError, match="Unknown quiz mode 'spaced'"):
        create_quiz_mode("spaced", CARDS)


def test_quiz_mode_factory_passes_rng_to_random_mode() -> None:
    first = drain(create_quiz_mode("random", CARDS, rng=random.Random(7)))
    second = drain(create_quiz_mode("random", CARDS, rng=random.Random(7)))

    assert first == second


@pytest.mark.parametrize("mode_class", [SequentialMode, RandomMode, AdaptiveMode])
def test_modes_reject_empty_deck(mode_class: type[QuizMode]) -> None:
    with pytest.raises(ValueError, match="at least one card"):
        mode_class([])


def test_quiz_mode_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        QuizMode(CARDS)  # type: ignore[abstract]


def test_sequential_mode_asks_cards_in_order_once() -> None:
    assert drain(SequentialMode(CARDS), wrong={"A", "B"}) == ["A", "B", "C", "D"]


def test_random_mode_shuffles_all_cards_without_changing_input() -> None:
    deck = list(CARDS)

    order = drain(RandomMode(deck, rng=random.Random(3)))

    assert sorted(order) == ["A", "B", "C", "D"]
    assert order != ["A", "B", "C", "D"]
    assert deck == CARDS


def test_adaptive_mode_behavior() -> None:
    mode = AdaptiveMode(CARDS)

    order = drain(mode, wrong={"A"})

    # "A" is missed every time: it comes back after one other card, ahead of
    # the unseen cards, until it has been asked max_attempts (3) times.
    assert order == ["A", "B", "A", "C", "A", "D"]


def test_adaptive_mode_stops_repeating_after_correct_answer() -> None:
    mode = AdaptiveMode(CARDS)
    order: list[str] = []
    missed_once: set[str] = set()

    while (card := mode.next_card()) is not None:
        order.append(card.front)
        correct = card.front != "B" or "B" in missed_once
        missed_once.add(card.front)
        mode.record_answer(card, correct)

    assert order == ["A", "B", "C", "B", "D"]


def test_adaptive_mode_without_misses_is_one_pass() -> None:
    assert drain(AdaptiveMode(CARDS)) == ["A", "B", "C", "D"]


def test_adaptive_mode_repeats_last_card_immediately_when_queue_is_empty() -> None:
    assert drain(AdaptiveMode([Flashcard("Z", "zulu")]), wrong={"Z"}) == [
        "Z",
        "Z",
        "Z",
    ]


def test_adaptive_mode_custom_gap_and_attempts() -> None:
    mode = AdaptiveMode(CARDS, retry_gap=0, max_attempts=2)

    assert drain(mode, wrong={"B"}) == ["A", "B", "B", "C", "D"]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [({"retry_gap": -1}, "retry_gap"), ({"max_attempts": 0}, "max_attempts")],
)
def test_adaptive_mode_validates_settings(kwargs: dict[str, int], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        AdaptiveMode(CARDS, **kwargs)


@pytest.mark.parametrize(
    ("answer", "expected", "result"),
    [
        ("alpha", "alpha", True),
        ("ALPHA", "alpha", True),
        ("  Alpha  ", "alpha", True),
        ("alpha", "Alpha ", True),
        ("alphabet", "alpha", False),
        ("", "alpha", False),
    ],
)
def test_is_correct_answer_is_case_insensitive(
    answer: str, expected: str, result: bool
) -> None:
    assert is_correct_answer(answer, expected) is result


def test_session_records_results_and_informs_mode() -> None:
    session = QuizSession(AdaptiveMode(CARDS[:2]))

    asked: list[str] = []
    while (card := session.next_card()) is not None:
        asked.append(card.front)
        session.submit_answer(
            "wrong" if card.front == "A" and len(asked) == 1 else card.back
        )

    assert asked == ["A", "B", "A"]
    assert session.stats.total_questions == 3
    assert session.stats.correct_answers == 2
    assert session.stats.missed_terms == ["A"]
    assert session.stats.per_card["A"].attempts == 2
    assert session.stats.per_card["A"].correct == 1


def test_session_submit_without_question_raises() -> None:
    session = QuizSession(SequentialMode(CARDS))

    with pytest.raises(RuntimeError, match="no question"):
        session.submit_answer("alpha")


def test_session_stats_accuracy() -> None:
    stats = SessionStats()
    assert stats.accuracy == 0.0

    stats.record(CARDS[0], True)
    stats.record(CARDS[1], False)
    stats.record(CARDS[1], False)

    assert stats.accuracy == pytest.approx(100 / 3)
    assert stats.missed_terms == ["B"]
