"""Entry point for the Flashcard Quizzer CLI.

Usage:
    python main.py --mode sequential --file data/glossary.json
    python main.py -m adaptive -f data/python_basics.json --stats
"""

from __future__ import annotations

import argparse
import sys

from data_loader import FlashcardLoadError, load_flashcards
from quiz_engine import MODES, QuizSession, create_quiz_mode
from ui import run_quiz


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Flashcard Quizzer: practise a JSON flashcard deck "
        "in the terminal.",
    )
    parser.add_argument(
        "-f",
        "--file",
        required=True,
        help="path to the JSON flashcard deck (for example data/glossary.json)",
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=list(MODES),
        default="sequential",
        help="quiz mode: sequential (deck order), random (shuffled) or "
        "adaptive (repeats missed cards); default: sequential",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="also show per-card statistics (attempts and correct answers) "
        "in the end-of-quiz summary",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments, load the deck and run the quiz.

    Args:
        argv: Command-line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        The process exit code: 0 on success, 1 if the deck cannot be loaded.
    """
    args = build_parser().parse_args(argv)

    try:
        cards = load_flashcards(args.file)
    except FlashcardLoadError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    session = QuizSession(create_quiz_mode(args.mode, cards))
    print(f"Loaded {len(cards)} cards from '{args.file}' ({args.mode} mode).")
    try:
        run_quiz(session, show_card_stats=args.stats)
    except KeyboardInterrupt:
        print("\nGoodbye!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
