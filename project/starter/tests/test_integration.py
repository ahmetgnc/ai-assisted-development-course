"""Integration tests: the CLI, the quiz loop and the summary together."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

import main
from data_loader import Flashcard
from quiz_engine import QuizSession, SequentialMode
from ui import GREEN, RED, colorize, format_summary, run_quiz

DECK = [
    {"front": "API", "back": "Application Programming Interface"},
    {"front": "DNS", "back": "Domain Name System"},
    {"front": "CPU", "back": "Central Processing Unit"},
]


class ScriptedInput:
    """Stand-in for ``input()`` that returns scripted answers in order.

    An answer may also be an exception instance, which is raised instead.
    """

    def __init__(self, answers: list[str | BaseException]) -> None:
        self._answers: Iterator[str | BaseException] = iter(answers)
        self.prompts: list[str] = []

    def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        answer = next(self._answers)
        if isinstance(answer, BaseException):
            raise answer
        return answer


@pytest.fixture
def deck_file(tmp_path: Path) -> Path:
    path = tmp_path / "deck.json"
    path.write_text(json.dumps({"cards": DECK}), encoding="utf-8")
    return path


def make_session() -> QuizSession:
    cards = [Flashcard(card["front"], card["back"]) for card in DECK]
    return QuizSession(SequentialMode(cards))


def test_full_session() -> None:
    output: list[str] = []
    answers = ScriptedInput(
        [
            "application programming interface",
            "Domain Name Service",
            "CENTRAL PROCESSING UNIT",
        ]
    )

    stats = run_quiz(make_session(), input_fn=answers, output_fn=output.append)

    assert stats.total_questions == 3
    assert stats.correct_answers == 2
    assert stats.accuracy == pytest.approx(66.666, rel=1e-3)
    assert stats.missed_terms == ["DNS"]
    text = "\n".join(output)
    assert colorize("Correct!", GREEN) in text
    assert colorize("Incorrect. The answer is: Domain Name System", RED) in text
    assert "| Total Questions | 3" in text
    assert "| Accuracy        | 66.7%" in text
    assert "| Missed Terms    | DNS" in text


@pytest.mark.parametrize(
    "stop", ["exit", "EXIT", KeyboardInterrupt(), EOFError()], ids=repr
)
def test_user_can_quit_early(stop: str | BaseException) -> None:
    output: list[str] = []
    answers = ScriptedInput(["Application Programming Interface", stop])

    stats = run_quiz(make_session(), input_fn=answers, output_fn=output.append)

    assert stats.total_questions == 1
    assert stats.accuracy == 100.0
    assert "Quiz ended early." in "\n".join(output)


def test_empty_answer_is_asked_again() -> None:
    output: list[str] = []
    answers = ScriptedInput(["", "   ", "exit"])

    stats = run_quiz(make_session(), input_fn=answers, output_fn=output.append)

    assert len(answers.prompts) == 3
    assert stats.total_questions == 0
    assert output.count("Please type an answer, or 'exit' to quit.") == 2


def test_summary_lists_each_missed_term_on_its_own_row() -> None:
    session = make_session()
    run_quiz(session, input_fn=ScriptedInput(["x", "y", "z"]), output_fn=lambda _: None)

    summary = format_summary(session.stats)

    assert "| Missed Terms    | API  |" in summary
    assert "|                 | DNS  |" in summary
    assert "|                 | CPU  |" in summary
    assert "Per-Card Statistics" not in summary


def test_summary_with_card_stats_and_no_misses() -> None:
    session = make_session()
    answers = ScriptedInput([card["back"] for card in DECK])
    run_quiz(session, input_fn=answers, output_fn=lambda _: None)

    summary = format_summary(session.stats, show_card_stats=True)

    assert "| Missed Terms    | None   |" in summary
    assert "Per-Card Statistics" in summary
    assert "| API  |        1 |       1 |" in summary


def test_main_runs_quiz_from_file(
    deck_file: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("builtins.input", ScriptedInput(["wrong", "exit"]))

    exit_code = main.main(["-m", "adaptive", "-f", str(deck_file), "--stats"])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "Loaded 3 cards" in out
    assert "(adaptive mode)" in out
    assert "| Missed Terms    | API" in out
    assert "Per-Card Statistics" in out


def test_main_reports_load_errors_without_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main.main(["--file", str(tmp_path / "missing.json")])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err.startswith("Error: File not found")
    assert "Traceback" not in captured.err


def test_main_handles_ctrl_c_outside_prompt(
    deck_file: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def interrupt(*_args: object, **_kwargs: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(main, "run_quiz", interrupt)

    assert main.main(["-f", str(deck_file)]) == 0
    assert "Goodbye!" in capsys.readouterr().out


def test_help_lists_all_flags(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main.main(["--help"])

    out = capsys.readouterr().out
    assert exc_info.value.code == 0
    for flag in ("--file", "-f", "--mode", "-m", "--stats"):
        assert flag in out


def test_invalid_mode_is_rejected_by_argparse(
    deck_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main.main(["-m", "spaced", "-f", str(deck_file)])

    assert exc_info.value.code == 2
    assert "invalid choice" in capsys.readouterr().err
