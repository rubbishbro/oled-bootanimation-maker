# Contributing

Thanks for taking the time to contribute.

## Development setup

```bash
git clone https://github.com/rubbishbro/oled-bootanimation-maker.git
cd oled-bootanimation-maker
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

This installs the package in editable mode together with MoviePy, pytest,
ruff and black.

## Checks before submitting

```bash
ruff check .
black --check .
pytest -q
```

To auto-format and auto-fix:

```bash
ruff check --fix .
black .
```

## Guidelines

- Keep the base install lightweight: NumPy and Pillow only. Anything that
  pulls in MoviePy belongs behind the `video` extra and must be imported
  lazily.
- Add or update tests under `tests/` for any behaviour change. At minimum,
  keep the packing round-trip tests green.
- Update `CHANGELOG.md` under `[Unreleased]`.
- Match the existing code style (black, line length 88, double quotes).

## Commit messages

Use short, imperative subjects, for example:

```
Add Floyd-Steinberg dithering option
Fix page-msb packing on 128x64 displays
```

## Reporting issues

Include:

- the exact command you ran,
- the input dimensions/duration,
- the packing mode and target size,
- Python / MoviePy / Pillow versions (`pip freeze`),
- the full traceback.
