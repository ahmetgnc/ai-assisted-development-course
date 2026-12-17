# AI Edit Log

This log records the AI interactions used to build the Flashcard Quizzer. The AI tool was **Claude Code**, run from the `project/starter` folder. I gave it the full project specification: the Project Overview, Instructions, Environment Setup and Rubric pages. I asked it to break the work into the phases from the Instructions page and to check its own work with pytest, black, isort, flake8 and mypy. Each entry covers one phase or one review finding: the prompt, what was generated, what the review found, and what was changed.

---

### 2026-12-17 - Phase 1: Data layer and validation

**Context:** The app needs to load flashcards from JSON in two formats (array and `{"cards": [...]}`) and fail with a friendly message instead of a traceback.

**AI Tool Used:** Claude Code

**Prompt/Request:** "Phase 1. Create `utils/file_handler.py` with a function that reads a UTF-8 JSON file and turns every failure (missing file, directory, unreadable, not UTF-8, invalid JSON) into one `FileHandlerError` with a readable message. Then create `data_loader.py` with a frozen `Flashcard` dataclass and `load_flashcards(path)`. Support both the array and the object format. Raise `FlashcardLoadError` if the deck is empty, the top-level type is wrong, `cards` is not a list, or a card is not an object or has a missing or empty `front`/`back`. Name the card's position in the message. Use type hints and docstrings. Standard library only."

**AI Response:** Two modules. `file_handler.py` checks existence and file type, then reads the text and parses it. It has separate handlers for `UnicodeDecodeError`, `OSError` and `json.JSONDecodeError`, and the JSON error message includes the line and column. `data_loader.py` splits the work into `_extract_entries` (format detection) and `_parse_card` (per-card validation). It also strips whitespace from `front` and `back`.

**Changes Made:**
- Checked the order of the `except` clauses. `UnicodeDecodeError` is a `ValueError`, not an `OSError`, so it needs its own handler. I kept it first and added a non-UTF-8 test to prove the path works.
- Checked that non-string values (`3`, `null`) and whitespace-only strings are rejected, not only missing keys. I added parametrized tests for each case.
- Kept the two exception types separate. `file_handler` stays generic, and `data_loader` translates its errors into flashcard errors. The CLI only needs to catch one exception.

**Reasoning:** A loader that only handles the happy path would crash later in the quiz loop, far from the real cause. A message such as "card #2 is missing the required 'front' field" lets the user fix the deck straight away.

**Outcome:** All error cases print one line and exit with code 1. The required tests `test_load_valid_flashcards_array`, `test_load_invalid_json` and `test_load_missing_required_field` pass.

**Lessons Learned:** Listing every failure case in the prompt gave complete error handling on the first try. Each listed case maps directly to a test.

---

### 2026-12-17 - Phase 2: Strategy and Factory for quiz modes, and the meaning of "adaptive"

**Context:** The spec asks for a `QuizMode` abstract base class, three concrete modes, and a factory that picks the mode from user input. "Adaptive" is only described as "prioritize cards the user previously got wrong".

**AI Tool Used:** Claude Code

**Prompt/Request:** "Phase 2. In `quiz_engine.py` implement the Strategy pattern: an abstract `QuizMode` with `next_card()` and a `record_answer(card, correct)` hook, plus `SequentialMode`, `RandomMode` (injectable `random.Random` for repeatable tests, must not change the caller's list) and `AdaptiveMode`. Add a factory `create_quiz_mode(name, cards)` backed by a registry dict, and a `QuizSession` context class that checks answers case-insensitively and keeps the session stats (total, correct, accuracy, missed terms)."

**AI Response:** The strategies, the factory and `QuizSession` as requested. `QuizSession` never branches on the mode type. It calls `next_card()` and `record_answer()`, so a new mode only needs a new class and one registry entry.

**Changes Made / Decisions:**
- **Defined "adaptive" so it can be tested.** A missed card goes back into the queue `retry_gap=1` positions ahead. It comes back after one other card, before the unseen cards. Immediate repetition would only test short-term memory.
- **Added `max_attempts=3`.** Without it, a user who never knows an answer would loop forever. The quiz must always end.
- **Rejected saving history to a file between runs.** The spec does not ask for it, and the required test `test_adaptive_mode_behavior` asks whether the mode "actually repeats incorrect questions", which is behavior within one session. Extra persistence would add file writes and new failure modes with no requirement behind them.
- Kept the `random` special case in the factory, because only `RandomMode` accepts an `rng` argument.

**Reasoning:** Vague requirements are where AI output drifts most. Writing the rule down as concrete parameters made it explainable and testable.

**Outcome:** `test_adaptive_mode_behavior` asserts the exact order `A, B, A, C, A, D` when card A is always missed. `test_quiz_mode_factory` checks every mode name, case-insensitively.

**Lessons Learned:** Before generating code, turn a vague requirement into a precise rule with limits. The limit (`max_attempts`) came from asking "what is the worst thing a user can do here?"

---

### 2026-12-17 - Phase 3: CLI smoke test found an unreadable summary table

**Context:** Phase 3 adds `ui.py` (quiz loop, green/red feedback, summary table, `exit`/Ctrl+C handling) and `main.py` (argparse with `-f`, `-m`, `--stats`).

**AI Tool Used:** Claude Code

**Prompt/Request:** "Phase 3. Build `ui.py` with `run_quiz(session, input_fn, output_fn)` so it can be tested without a terminal. Show 'Correct!' in green and 'Incorrect. The answer is: ...' in red, using ANSI codes (no new dependency). Re-ask on empty input. Quit on 'exit', Ctrl+C or Ctrl+D and still print the summary. Then write `main.py` with argparse: `-f/--file` (required), `-m/--mode` (choices from the factory registry), `--stats` (adds per-card statistics to the summary). Before writing tests, run the app manually against both sample decks."

**AI Response:** The two modules as described. The first summary put all missed terms on one row, joined with commas.

**Changes Made:** In the manual smoke test with `data/python_basics.json`, two missed cards gave a table more than 100 characters wide, because the "terms" in that deck are full questions. I changed `format_summary` to put each missed term on its own row, with "None" when nothing was missed.

**Reasoning:** The output was technically correct but hard to read, and a unit test written from the AI's own assumptions would not have caught it. Running the real app with the real data did.

**Outcome:** The summary stays as narrow as its longest term. `test_summary_lists_each_missed_term_on_its_own_row` protects the layout.

**Lessons Learned:** Always run AI-generated UI code with the real data before trusting it. The sample decks were not shaped the way the first draft assumed.

---

### 2026-12-17 - Test suite: a failing test exposed a default-argument bug

**Context:** The required tests (`test_flashcard_loader.py`, `test_quiz_modes.py`, `test_integration.py` with `test_full_session`), plus edge cases, to reach more than 80% coverage.

**AI Tool Used:** Claude Code

**Prompt/Request:** "Write the pytest suite. Use exactly the test names from the Instructions page and add edge cases: every invalid deck shape, empty input, `exit`, Ctrl+C, Ctrl+D, the `--help` output, an invalid mode, a missing file reported without a traceback. Drive the quiz with a scripted input function, and test `main()` end to end by monkeypatching `builtins.input`. Run with `--cov=.`."

**AI Response:** 66 tests. On the first run, 64 passed and 2 failed.

**Changes Made:**
1. `test_main_runs_quiz_from_file` failed with "reading from stdin while output is captured". The cause was a real bug in the generated `ui.py`. The signature `run_quiz(..., input_fn=input)` binds the built-in `input` when the function is *defined*, so patching `builtins.input` later has no effect. I changed the defaults to `None` and look up `input`/`print` when the function is called.
2. `test_summary_lists_each_missed_term_on_its_own_row` failed because the *test* was wrong: it expected a column 3 characters wide, but "0.0%" makes it 4. I fixed the expected string, not the code.

**Reasoning:** A failing test does not always mean the code is wrong. I read the assertion output before deciding which side to fix. One failure was a code bug, the other a test bug.

**Outcome:** 66/66 tests pass, with 99% coverage overall (`data_loader.py`, `quiz_engine.py`, `ui.py` and `file_handler.py` at 100%).

**Lessons Learned:** Mutable or bound default arguments are a classic Python trap that AI still produces. AI-written tests need the same review as AI-written code.

---

### 2026-12-17 - Quality tools: isort changed files it should not touch

**Context:** The Definition of Done requires black, flake8 and mypy to pass. The course config also lists isort.

**AI Tool Used:** Claude Code

**Prompt/Request:** "Run `python -m black .`, `python -m isort .`, `python -m flake8 .` and `python -m mypy .` and fix every issue. Configure the tools so they agree with each other and skip virtual environments. Enforce type hints on every function."

**AI Response:** A `setup.cfg`: flake8 `max-line-length = 88` and `E203` ignored, so it agrees with black; mypy `disallow_untyped_defs = True`, so a missing type hint fails the build; isort `profile = black`; venv/htmlcov excluded. black reformatted four files. flake8 and mypy reported no issues.

**Changes Made:** `git status` showed that `isort .` had also rewritten the four starter scripts in `.claude/commands/`. These are extension-less Python files that belong to the course starter. I restored them with `git checkout -- .claude/commands/` and added `extend_skip = .claude` to the isort config.

**Reasoning:** A tool run that silently edits files outside the project's own code is a side effect a reviewer would not expect. Checking `git status` after every automated change caught it.

**Outcome:** black, isort, flake8 and mypy all pass, and the starter files are unchanged.

**Lessons Learned:** After an AI agent or a formatter runs, review the whole diff, not only the files you asked about.

---

### 2026-12-17 - Documentation checked against real output

**Context:** The README must describe setup, features and usage. The report must explain the patterns and the AI process.

**AI Tool Used:** Claude Code

**Prompt/Request:** "Rewrite README.md for this application: features, install steps, every flag, usage examples, how to add a deck or a new mode, and how to run the tests and linters. Use only output you have actually seen from the app, not invented examples."

**AI Response:** A README with a flag table, an architecture sketch and an example session.

**Changes Made:** I checked the example session and the error example against real runs of `python main.py -m adaptive -f data/python_basics.json` and `python main.py -f data/missing.json`. I also checked that the stated test count and coverage match the last pytest run.

**Reasoning:** Documentation that does not match the program misleads the next developer more than having no documentation.

**Outcome:** Every command in the README has been run and works as described.

**Lessons Learned:** Ask the AI to base examples on real output. Then verify them anyway.

---

## Summary Statistics

- **Total AI interactions (logged):** 6
- **Modules generated:** 5 application modules (`main.py`, `data_loader.py`, `quiz_engine.py`, `ui.py`, `utils/file_handler.py`) and 3 test modules
- **Code changed after review:** the summary layout in `ui.py`, the `run_quiz` default arguments, one test expectation, and the isort configuration
- **Most helpful AI interaction:** Phase 2, where the Strategy/Factory structure made the modes easy to test one by one
- **Most challenging AI interaction:** the test-suite run, where one failure was a code bug and the other a test bug
- **Biggest lesson learned:** run the real program and read the whole diff; passing tests written by the same AI are not enough on their own
