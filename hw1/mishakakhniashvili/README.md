# HW1 - Golden Test Evaluation Reporter

## Setup

Run from the team repository root using Python 3.11
or later.

Create a virtual environment:

    python -m venv .venv

Activate it in Git Bash on Windows:

    source .venv/Scripts/activate

On Linux or macOS:

    source .venv/bin/activate

Install the test dependency:

    python -m pip install pytest

The feature itself uses only the Python standard library.

## Run

    python hw1/mishakakhniashvili/src/evaluate.py '{"cases":[{"id":"g1","expected":"answered","actual":"answered"}]}'

## Test

    python -m pytest -q hw1/mishakakhniashvili

See golden.md for the documented golden cases.

No API key or external model requests are required.

These setup instructions were added during the
December 9 retrospective reproducibility audit.
