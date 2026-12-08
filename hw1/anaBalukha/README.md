# HW1 - Structured Conversation Drift Checker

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

    python hw1/anaBalukha/src/drift_checker.py '{"state":{"database":"PostgreSQL"},"candidate":{"database":"MongoDB"}}'

## Test

    python -m pytest -q hw1/anaBalukha

See golden.md for the documented golden cases.

No API key or external model requests are required.

These setup instructions were added during the
December 9 retrospective reproducibility audit.
