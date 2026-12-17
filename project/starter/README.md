# Flashcard Quizzer

A command-line flashcard app that helps new hires memorize terms such as server acronyms. It loads a deck from a JSON file, asks the cards in sequential, random or adaptive order, gives immediate colored feedback, and ends with a summary of the session.

The application was built with an AI coding agent (Claude Code) and reviewed, tested and refined step by step. The process is documented in [`docs/ai_edit_log.md`](docs/ai_edit_log.md) and [`docs/final_report.md`](docs/final_report.md).

## Features

- **Two deck formats**: a plain array `[{"front": ..., "back": ...}]` or an object `{"cards": [...]}`.
- **Validation with friendly errors**: a missing file, malformed JSON, a wrong structure, or a card without a non-empty `front`/`back` stops the app with a one-line message that names the problem (and the card number), never a traceback.
- **Quiz loop**: shows the front of each card, reads your answer, compares it with the back (case-insensitive, surrounding spaces ignored), and prints **Correct** in green or **Incorrect** in red with the right answer.
- **Three quiz modes** (Strategy pattern, chosen by a Factory):
  - `sequential`: cards 1 to N in deck order.
  - `random`: the deck shuffled.
  - `adaptive`: a card you miss comes back after one other card, ahead of the cards you have not seen yet. Each card is asked at most 3 times, so the quiz always ends.
- **Session summary**: Total Questions, Correct Answers, Accuracy % and the list of missed terms.
- **`--stats`**: adds a per-card table (attempts and correct answers) to the summary.
- **Graceful exit**: type `exit` or press `Ctrl+C` (or `Ctrl+D`) at any time. You still get the summary for the questions you answered. An empty answer is asked again instead of being marked wrong.

## Requirements

- Python 3.10 or higher
- The app uses only the Python standard library. The development tools (pytest, pytest-cov, black, flake8, isort, mypy, ...) are listed in `requirements.txt`.

## Installation

In the provided workspace:

```bash
cd /voc/work/project/starter
python -m pip install -r requirements.txt
```

On your own computer, create a virtual environment first:

```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Usage

```bash
python main.py --help
python main.py --mode sequential --file data/glossary.json
python main.py -m random -f data/glossary.json
python main.py -m adaptive -f data/python_basics.json
python main.py -m adaptive -f data/python_basics.json --stats
```

| Flag | Description |
| --- | --- |
| `-f`, `--file` | Path to the JSON deck (required). |
| `-m`, `--mode` | `sequential` (default), `random` or `adaptive`. |
| `--stats` | Also show per-card statistics in the summary. |
| `-h`, `--help` | Show all flags. |

Example session:

```text
$ python main.py -m adaptive -f data/python_basics.json
Loaded 8 cards from 'data/python_basics.json' (adaptive mode).
Type your answer and press Enter. Type 'exit' to quit.

Question 1: Which keyword defines a function?
Your answer: def
Correct!

Question 2: Which built-in function returns the length of a list?
Your answer: size
Incorrect. The answer is: len

Question 3: Which keyword starts a loop over the items of a sequence?
Your answer: for
Correct!

Question 4: Which built-in function returns the length of a list?
Your answer: len
Correct!
...

Session Summary
+-----------------+-------------------------------------------------------+
| Total Questions | 9                                                     |
| Correct Answers | 8                                                     |
| Accuracy        | 88.9%                                                 |
| Missed Terms    | Which built-in function returns the length of a list? |
+-----------------+-------------------------------------------------------+
```

If the deck is invalid, the app exits with code 1:

```text
$ python main.py -f data/missing.json
Error: File not found: 'data/missing.json'.
```

## Adding your own deck

Put a JSON file in `data/` using either format:

```json
[
  {"front": "SSH", "back": "Secure Shell"}
]
```

```json
{
  "cards": [
    {"front": "Which keyword defines a function?", "back": "def"}
  ]
}
```

## Project structure

```
starter/
├── main.py              # CLI entry point (argparse, error handling)
├── data_loader.py       # Flashcard model, deck loading and validation
├── quiz_engine.py       # QuizMode strategies, factory, QuizSession, stats
├── ui.py                # Quiz loop, colored feedback, summary tables
├── utils/
│   └── file_handler.py  # Safe JSON file reading
├── data/                # Flashcard decks
├── tests/               # pytest suite
├── docs/                # AI edit log, final report, templates
└── setup.cfg            # flake8, mypy, isort, pytest and coverage settings
```

```
main.py ──> data_loader.py ──> utils/file_handler.py
   │
   ├──> quiz_engine.py: create_quiz_mode() ──> QuizMode
   │                                          ├── SequentialMode
   │                                          ├── RandomMode
   │                                          └── AdaptiveMode
   │                    QuizSession (uses a QuizMode, keeps SessionStats)
   └──> ui.py: run_quiz(session) ──> format_summary(stats)
```

To add a new mode (for example spaced repetition), subclass `QuizMode` in `quiz_engine.py`, implement `next_card()` (and `record_answer()` if it adapts), and register it in `MODES`. The CLI picks it up automatically.

## Testing and code quality

```bash
python -m pytest tests/
python -m pytest --cov=. --cov-report=html     # HTML report in htmlcov/
python -m black --check .
python -m isort --check-only .
python -m flake8 .
python -m mypy .
```

Current results: 66 tests pass, 99% coverage, and black, isort, flake8 and mypy report no issues.

## License

[License](../../LICENSE.txt)
