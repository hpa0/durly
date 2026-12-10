# Contributing to durly

Thanks for helping out. Bug reports, small fixes and new test cases are all welcome.

## Setup

```sh
git clone https://github.com/YOUR-USERNAME/durly
cd durly
pip install -e .
python -m unittest discover -s tests -v
```

## Guidelines

- Keep the library dependency-free and typed.
- Every behavior change needs a test in `tests/test_durly.py`.
- Parsing should stay strict: when an input is ambiguous (months, years, bare numbers), raise `DurationError` instead of guessing.
- Update `README.md` and `CHANGELOG.md` when behavior changes.

## Good first issues

Look for the `good first issue` label. Typical starting points are extra test cases for odd inputs, documentation improvements, and support for additional unit aliases.

## Pull requests

1. Fork the repo and create a branch.
2. Make your change with tests.
3. Make sure CI passes, then open a PR describing what changed and why.
