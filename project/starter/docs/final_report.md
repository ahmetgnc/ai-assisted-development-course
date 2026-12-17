# AI-Assisted Development Project Report

**Student Name:** Ahmet Genc  
**Project Title:** The Flashcard Quizzer  
**Date:** 2026-12-17

## Executive Summary

I built the Flashcard Quizzer, a command-line app that helps new hires memorize terms such as server acronyms. It loads a deck from a JSON file, quizzes the user in sequential, random or adaptive mode, gives immediate colored feedback, and ends with a summary of the total questions, accuracy and missed terms.

I wrote no application code by hand. I acted as the architect and reviewer: I split the specification into phases, prompted Claude Code for each phase, ran and tested what it produced, and asked for changes when the result was wrong or unclear. The most valuable moments came from review: a manual run, a failing test and a `git status` check each found a problem the generated code did not show by itself.

## Project Overview

### Problem Statement
New hires must learn many internal acronyms. The team wanted a lightweight terminal tool that loads cards from JSON, offers different quiz modes, and has code clean enough to extend later, for example with spaced repetition.

### Solution Approach
- **Architecture:** one module per concern. `utils/file_handler.py` reads JSON safely; `data_loader.py` validates decks; `quiz_engine.py` holds the quiz logic; `ui.py` handles terminal input and output; `main.py` handles arguments.
- **Technology:** Python 3.10+ and the standard library only (`argparse`, `json`, `dataclasses`, `abc`, `random`). Colors use ANSI codes, so the app has no runtime dependencies.
- **Testability:** the quiz loop receives its input and output functions as parameters, and `RandomMode` accepts a seeded random generator, so every behavior can be tested without a terminal.

### Final Features
- [x] Loading decks in array and object format, with validation and one-line error messages
- [x] A quiz loop with case-insensitive answer checking and green/red feedback
- [x] Sequential, random and adaptive modes
- [x] A session summary table (Total Questions, Accuracy %, missed terms)
- [x] `--stats`: per-card attempts and correct answers
- [x] Graceful exit with `exit`, Ctrl+C or Ctrl+D; empty answers are asked again

## AI Collaboration Experience

### AI Tools Used
- [x] Claude (Claude Code)
- [ ] GitHub Copilot
- [ ] ChatGPT

### Collaboration Workflow
1. **Prompt structure:** each prompt named the files to create, the exact behavior, the error cases, and constraints such as type hints, docstrings and standard library only.
2. **Tasks given to the AI:** module generation, test generation, tool configuration and documentation.
3. **Review:** I read each module against the code review checklist, ran the app with both sample decks, then ran pytest, black, isort, flake8 and mypy.
4. **Refinement:** when something was wrong, I described the observed problem and the expected behavior, and asked for a targeted fix rather than a rewrite.

### Most Valuable AI Interactions

#### Example 1: Strategy and Factory for the quiz modes
**Context:** Three ways to choose the next card. **AI Prompt:** an abstract `QuizMode` with `next_card()` and `record_answer()`, three subclasses, and a factory backed by a registry. **AI Response:** clean classes and a `QuizSession` that never checks which mode it runs. **My Changes:** I defined "adaptive" precisely (a missed card returns after one other card, at most three attempts) and rejected saving history to a file because nothing in the spec asks for it. **Outcome:** each mode is tested on its own, and a new mode needs one class and one registry entry.

#### Example 2: An unreadable summary table
**Context:** The first manual run. **AI Response:** missed terms joined with commas on one row. **My Changes:** one term per row. The questions in `python_basics.json` made the original table more than 100 characters wide. **Outcome:** a narrow, readable table and a test that protects the layout.

#### Example 3: A default-argument bug
**Context:** The integration test for `main()`. **AI Response:** `run_quiz(..., input_fn=input)`. **My Changes:** the default binds the built-in `input` when the function is defined, so patching it in tests had no effect. I changed the defaults to `None` and resolve them at call time. **Outcome:** the CLI can be tested end to end.

### Challenges with AI Collaboration
- **Vague requirements:** "prioritize cards the user previously got wrong" could mean many things. The AI would have picked one interpretation silently, so I had to set the rule and its limits myself.
- **Tests are not automatically right:** one failing test was a code bug, another was a wrong expectation in the AI-written test. I had to read each assertion before choosing what to fix.
- **Tool side effects:** `isort .` rewrote the starter scripts in `.claude/commands/`. Only checking the whole diff revealed it.
- **Strengths:** boilerplate, docstrings, parametrized tests and argparse setup were fast and reliable.

## Software Engineering Practices

### Code Quality Measures
- [x] Code formatting (Black, isort)
- [x] Linting (flake8, mypy)
- [x] Type hints (enforced by mypy `disallow_untyped_defs`)
- [x] Documentation/comments (docstrings on all public functions and classes)
- [x] Error handling (custom exceptions, no tracebacks for the user)

### Testing Strategy
I wrote unit tests for the loader, each mode, the factory and the stats, and integration tests that drive the whole quiz through `main()` with scripted input. Edge cases include every invalid deck shape, non-UTF-8 files, permission errors, empty answers, `exit`, Ctrl+C, Ctrl+D, an invalid mode and `--help`. All 66 tests pass, with 99% coverage. I did not use strict TDD, but the tests were written right after each phase and caught two real problems.

### Design Patterns Used
- **Strategy:** `QuizMode` and its subclasses in `quiz_engine.py`. Selecting the next card is one task with three algorithms, so each algorithm lives in its own class and `QuizSession` depends only on the interface. I chose it because it serves a real purpose: the spec already expects a spaced-repetition mode later.
- **Factory:** `create_quiz_mode()` turns the `--mode` string into a strategy. `main.py` takes its argparse choices from the same `MODES` registry, so the CLI and the factory cannot disagree.

### Code Structure and Organization
Dependencies only point inward: `main` uses the other modules and nothing imports `main` or `ui`. During review I refactored the summary layout and the `run_quiz` defaults, and kept `file_handler` free of flashcard concepts.

## Technical Challenges and Solutions

### Challenge 1: Making the adaptive mode end
**Problem:** Re-queuing every missed card could loop forever. **Solution:** `max_attempts=3` and a `retry_gap`. **AI Involvement:** the AI implemented the queue; I set the rule. **Lessons Learned:** ask "what is the worst a user can do?" before accepting an algorithm.

### Challenge 2: Testing interactive input
**Problem:** `input()` blocks tests. **Solution:** injectable input/output functions and a scripted-input helper. **AI Involvement:** the AI wrote the helper; a failing test exposed the default-argument bug (Example 3). **Lessons Learned:** design for testing from the first prompt.

## Code Quality Analysis

### Metrics
- Lines of code: 661 application lines and 524 test lines
- Test coverage: 99%
- Number of functions/classes: 11 classes and 28 functions/methods
- Linting score: 0 flake8 errors, 0 mypy errors; black and isort clean

### Self-Assessment
- **Code Readability:** 5. Small modules, descriptive names and docstrings.
- **Code Maintainability:** 5. A new mode needs no changes outside `quiz_engine.py`.
- **Test Quality:** 4. Wide edge-case coverage; property-based tests could add more.
- **Documentation:** 5. README, AI log and report were checked against real runs.

## Learning Outcomes

### Technical Skills Developed
Strategy and Factory patterns, dependency injection for testability, argparse, pytest monkeypatching, and making black, flake8, isort and mypy agree.

### AI Collaboration Skills
Prompts that list the error cases produce better error handling. Turning vague requirements into exact rules has to happen before generation. AI output, including AI-written tests, needs the same review as human code.

### Software Engineering Insights
Separation of concerns made each part testable on its own. A pattern is worth it when the variation is real.

## Reflection

### What Worked Well
Short, phase-based prompts with explicit constraints, manual runs before writing tests, and checking `git status` after every automated change. I am most proud of how simply a new quiz mode can be added.

### What Could Be Improved
I would write the required test names into the very first prompt, and run the formatters with a narrower scope from the start.

### Future Enhancements
Spaced repetition with saved history, a `--seed` option, and a `--no-color` option.

## Conclusion

AI made writing code fast, but quality came from review: running the program, reading failures carefully and checking the whole diff. I will keep using small, precise prompts, injectable dependencies, and automated quality gates in my future work.

## Appendices

### Appendix A: AI Interaction Log
See `docs/ai_edit_log.md`. Key entries: Phase 2 (defining adaptive mode), Phase 3 (the summary layout) and the test-suite entry (the default-argument bug).

### Appendix B: Code Statistics
`python -m pytest --cov=. --cov-report=html`: 66 passed, 99% coverage (HTML report in `htmlcov/`).

### Appendix C: Additional Resources
`ai_guidance/code_review_checklist.md` and `docs/design_patterns.md`.
