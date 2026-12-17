# AI-Assisted Software Development: Exercises and Final Project

This repository contains my work for a course on building software with AI coding assistants. The course is about engineering ownership of AI-generated code: reviewing it like an engineer, recognizing common AI pitfalls, prompting with structure, assessing risk, and collaborating with AI across the whole development cycle.

It has two parts:

- **Lessons 1-5:** hands-on exercises, one folder per lesson.
- **Final project:** [The Flashcard Quizzer](project/starter/), a production-ready command-line app built with Claude Code, reviewed and refined until it met the specification.

## Repository Structure

```
.
├── lesson-1-review-code-like-an-engineer/              # Systematic code review
├── lesson-2-patterns-and-pitfalls-in-ai-generated-code/ # Context gaps, phantom dependencies, over-engineering
├── lesson-3-prompt-with-purpose/                       # Structured (XML) prompting
├── lesson-4-risks-responsibilities/                    # Security, ethical and reliability risk
├── lesson-5-collaborate-with-ai-throughout-development/ # Plan, generate, test, refactor, document
├── project/
│   └── starter/                                        # Final project: Flashcard Quizzer CLI
├── LICENSE.txt
└── README.md
```

| Lesson | Topic | Exercises |
| --- | --- | --- |
| [Lesson 1](lesson-1-review-code-like-an-engineer/exercises/) | Review Code Like an Engineer | Reviewing data processing, authentication security, dependency validation, API error handling and database operations |
| [Lesson 2](lesson-2-patterns-and-pitfalls-in-ai-generated-code/) | Patterns and Pitfalls in AI-Generated Code | The context gap, phantom dependencies and over-engineering patterns |
| [Lesson 3](lesson-3-prompt-with-purpose/exercises/) | Prompt with Purpose | Preventing those pitfalls with structured prompts (`<task>`, `<context>`, `<constraints>`, `<example>`) |
| [Lesson 4](lesson-4-risks-responsibilities/exercises/) | Risks, Responsibilities, and the Limits of Trust | Security vulnerability, ethical impact, reliability and complete risk assessments |
| [Lesson 5](lesson-5-collaborate-with-ai-throughout-development/) | Collaborate with AI Throughout Development | An expense tracker CLI: planning, code generation, test creation, refactoring and documentation |

Each exercise folder has its own `README.md` with the steps, commands and expected results.

## Getting Started

```bash
git clone <repository-url>
cd <repository-folder>
```

### Dependencies

- Python 3.10 or higher
- pytest for the exercises. Some exercises list extra packages in their own `requirements.txt`.
- The final project's tools are in `project/starter/requirements.txt`: pytest, pytest-cov, black, isort, flake8 and mypy. The application itself uses only the standard library.

### Installation

1. Create and activate a virtual environment in the repository root:

   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

2. Install the tools:

   ```bash
   python -m pip install -r project/starter/requirements.txt
   ```

3. Run an exercise, for example:

   ```bash
   cd lesson-5-collaborate-with-ai-throughout-development/exercises/concept1-ai-planning-collaboration/starter
   python -m pytest -v
   ```

## Final Project: The Flashcard Quizzer

A command-line flashcard app that helps new hires memorize terms such as server acronyms. It loads a deck from JSON, quizzes the user in **sequential**, **random** or **adaptive** mode, gives green/red feedback, and ends with a summary of total questions, accuracy and missed terms.

```bash
cd project/starter
python main.py --help
python main.py --mode sequential --file data/glossary.json
python main.py -m adaptive -f data/python_basics.json --stats
```

| Flag | Description |
| --- | --- |
| `-f`, `--file` | Path to the JSON deck (required). Both `[{"front", "back"}]` and `{"cards": [...]}` are supported. |
| `-m`, `--mode` | `sequential` (default), `random` or `adaptive` (missed cards come back before the remaining ones). |
| `--stats` | Also show per-card statistics in the summary. |

Type `exit` or press `Ctrl+C` at any time to quit.

**Highlights**

- Modular design: `main.py` (CLI), `data_loader.py`, `quiz_engine.py`, `ui.py` and `utils/file_handler.py`
- **Strategy** pattern for the quiz modes (`QuizMode` abstract base class) and a **Factory** (`create_quiz_mode`) that picks the mode from `--mode`
- Friendly one-line errors for missing or malformed decks, never a traceback
- Type hints on every function, enforced by mypy

Documentation:

- [Application README](project/starter/README.md): setup, features, usage and project structure
- [AI interaction log](project/starter/docs/ai_edit_log.md): prompts, AI output, review findings and fixes
- [Final report](project/starter/docs/final_report.md): design decisions, AI collaboration and reflection

## Testing

Final project (run from `project/starter`):

```bash
python -m pytest tests/
python -m pytest --cov=. --cov-report=html
python -m black --check .
python -m isort --check-only .
python -m flake8 .
python -m mypy .
```

Current results: 66 tests pass with 99% coverage, and black, isort, flake8 and mypy report no issues.

Exercises: run `python -m pytest -v` inside an exercise's `starter/` folder. Some exercises start with failing tests on purpose, and they pass once the exercise is complete. See each exercise's README.

### Break Down Tests

| Test file (final project) | What it checks |
| --- | --- |
| `tests/test_flashcard_loader.py` | Both deck formats, malformed JSON, cards without a `back`, missing files, non-UTF-8 files, empty decks and wrong types |
| `tests/test_quiz_modes.py` | The factory returns the right class, adaptive mode repeats missed cards, sequential order, random shuffling, case-insensitive answers and accuracy |
| `tests/test_integration.py` | A full 3-question session with final stats, quitting with `exit` or Ctrl+C, empty answers, the summary tables, `--help` and load errors through `main()` |

## Project Instructions

The final project meets the course specification:

- Loads flashcards from JSON in array or object format, and validates the structure with helpful error messages
- Quiz loop: shows the front, reads the answer, compares it with the back case-insensitively, and gives immediate feedback
- Sequential, random and adaptive quiz modes using the Strategy pattern, selected by a Factory
- An end-of-quiz summary table: Total Questions, Accuracy % and missed terms
- argparse flags `-f`, `-m` and `--stats`; colored output; graceful exit with `exit` or Ctrl+C
- Type hints everywhere, a pytest suite with more than 80% coverage, and no flake8 errors
- Deliverables: source code and `data/` decks, `tests/`, `docs/ai_edit_log.md`, `docs/final_report.md` and `README.md`

## Built With

* [Python 3](https://www.python.org/) - Programming language
* [pytest](https://docs.pytest.org/) and [pytest-cov](https://pytest-cov.readthedocs.io/) - Testing and coverage
* [Black](https://black.readthedocs.io/) and [isort](https://pycqa.github.io/isort/) - Code formatting and import ordering
* [flake8](https://flake8.pycqa.org/) - Linting
* [mypy](https://mypy.readthedocs.io/) - Static type checking
* [Claude Code](https://claude.com/claude-code) - AI coding agent used throughout the course and the final project

## License

[License](LICENSE.txt)
