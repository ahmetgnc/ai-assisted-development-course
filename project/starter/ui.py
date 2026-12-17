"""Terminal user interface for the Flashcard Quizzer.

All console input and output lives here. The input and output functions are
injectable so the quiz loop can be tested without a real terminal.
"""

from __future__ import annotations

from typing import Callable

from quiz_engine import QuizSession, SessionStats

GREEN = "\033[32m"
RED = "\033[31m"
RESET = "\033[0m"

EXIT_COMMAND = "exit"

InputFn = Callable[[str], str]
OutputFn = Callable[[str], None]


def colorize(text: str, color: str) -> str:
    """Wrap ``text`` in an ANSI color code."""
    return f"{color}{text}{RESET}"


def format_summary(stats: SessionStats, show_card_stats: bool = False) -> str:
    """Build the end-of-quiz summary table.

    Args:
        stats: The session results.
        show_card_stats: Also list attempts and correct answers per card
            (the ``--stats`` flag).

    Returns:
        The table as a multi-line string.
    """
    rows = [
        ("Total Questions", str(stats.total_questions)),
        ("Correct Answers", str(stats.correct_answers)),
        ("Accuracy", f"{stats.accuracy:.1f}%"),
    ]
    # One missed term per row keeps the table narrow even for long questions.
    missed = stats.missed_terms or ["None"]
    rows.append(("Missed Terms", missed[0]))
    rows.extend(("", term) for term in missed[1:])
    label_width = max(len(label) for label, _ in rows)
    value_width = max(len(value) for _, value in rows)
    border = f"+-{'-' * label_width}-+-{'-' * value_width}-+"

    lines = ["", "Session Summary", border]
    for label, value in rows:
        lines.append(f"| {label:<{label_width}} | {value:<{value_width}} |")
    lines.append(border)

    if show_card_stats and stats.per_card:
        lines.extend(_format_card_stats(stats))
    return "\n".join(lines)


def _format_card_stats(stats: SessionStats) -> list[str]:
    """Build the per-card statistics table shown with ``--stats``."""
    headers = ("Card", "Attempts", "Correct")
    term_width = max(len(headers[0]), *(len(term) for term in stats.per_card))
    border = f"+-{'-' * term_width}-+-{'-' * len(headers[1])}-+-{'-' * 7}-+"
    lines = [
        "",
        "Per-Card Statistics",
        border,
        f"| {headers[0]:<{term_width}} | {headers[1]} | {headers[2]} |",
        border,
    ]
    for term, card_stats in stats.per_card.items():
        lines.append(
            f"| {term:<{term_width}} | {card_stats.attempts:>8} "
            f"| {card_stats.correct:>7} |"
        )
    lines.append(border)
    return lines


def run_quiz(
    session: QuizSession,
    input_fn: InputFn | None = None,
    output_fn: OutputFn | None = None,
    show_card_stats: bool = False,
) -> SessionStats:
    """Run the interactive quiz loop until the deck is done or the user quits.

    The user can type ``exit`` or press Ctrl+C (or Ctrl+D) at any prompt to
    stop early; the summary is still shown for the questions answered.

    Args:
        session: The quiz session to run.
        input_fn: Function that reads one line of user input; defaults to
            the built-in ``input`` (looked up at call time).
        output_fn: Function that prints one message; defaults to ``print``.
        show_card_stats: Add the per-card table to the summary.

    Returns:
        The final session statistics.
    """
    input_fn = input_fn or input
    output_fn = output_fn or print
    output_fn(f"Type your answer and press Enter. Type '{EXIT_COMMAND}' to quit.")
    question_number = 0

    while (card := session.next_card()) is not None:
        question_number += 1
        output_fn(f"\nQuestion {question_number}: {card.front}")

        answer = _read_answer(input_fn, output_fn)
        if answer is None:
            output_fn("\nQuiz ended early.")
            break

        result = session.submit_answer(answer)
        if result.correct:
            output_fn(colorize("Correct!", GREEN))
        else:
            output_fn(colorize(f"Incorrect. The answer is: {result.card.back}", RED))

    output_fn(format_summary(session.stats, show_card_stats))
    return session.stats


def _read_answer(input_fn: InputFn, output_fn: OutputFn) -> str | None:
    """Read a non-empty answer; return ``None`` if the user wants to quit."""
    while True:
        try:
            answer = input_fn("Your answer: ").strip()
        except (KeyboardInterrupt, EOFError):
            return None
        if answer.lower() == EXIT_COMMAND:
            return None
        if answer:
            return answer
        output_fn(f"Please type an answer, or '{EXIT_COMMAND}' to quit.")
